import anthropic, fitz, uuid, json, re
from database import Session, Document, init_db
from rate_limiter import claude_limiter
from audit_logger import log_ai_call
from file_validator import validate_upload, FileValidationError
from dotenv import load_dotenv

load_dotenv()

PROMPT_VERSION = "v1.1"

EXTRACTION_PROMPT = """You are a legal document analyst for PLS Solicitors, a UK conveyancing firm.

Analyse the document text below and return ONLY a raw JSON object — no markdown, no code fences, no explanation.

The JSON must have exactly these fields:
{
  "doc_type": "one of: title_deed, mortgage_offer, local_authority_search, id_check, sdlt_form, other",
  "client_name": "full name as string or null",
  "property_addr": "full address as string or null",
  "key_date": "most important date in YYYY-MM-DD format or null",
  "confidence": "one of: high, medium, low",
  "flags": ["list of concerns or empty array"]
}

Rules:
- Return ONLY the JSON object, starting with { and ending with }
- Do not wrap in backtick json or any other formatting
- If a field cannot be determined, use null
- flags must always be an array, even if empty

Document text:
"""

def clean_json(raw: str) -> str:
    raw = raw.strip()
    raw = re.sub(r"\^```(?:json)?", "", raw, flags=re.IGNORECASE).strip()
    raw = re.sub(r"```$", "", raw).strip()
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    return match.group(0) if match else raw

def extract_text_from_pdf(pdf_path: str) -> str:
    doc = fitz.open(pdf_path)
    text = ""
    for page in doc:
        text += page.get_text()
    doc.close()
    return text[:8000]

def process_document(pdf_path: str) -> dict:
    try:
        file_info = validate_upload(pdf_path)
    except FileValidationError as e:
        return {"error": str(e), "path": pdf_path}

    text = extract_text_from_pdf(pdf_path)
    if not text.strip():
        return {"error": "No extractable text found in PDF", "path": pdf_path}

    claude_limiter.acquire()
    client = anthropic.Anthropic()
    message = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=512,
        messages=[{"role": "user", "content": EXTRACTION_PROMPT + text}]
    )

    raw = message.content[0].text
    tokens_in  = message.usage.input_tokens
    tokens_out = message.usage.output_tokens

    try:
        result = json.loads(clean_json(raw))
    except json.JSONDecodeError:
        print(f"  Raw Claude response: {raw}")
        result = {"doc_type": "other", "client_name": None,
                  "property_addr": None, "key_date": None,
                  "confidence": "low", "flags": ["Claude response was not valid JSON"]}

    init_db()
    session = Session()
    doc = Document(
        id            = str(uuid.uuid4()),
        filename      = file_info["filename"],
        doc_type      = result.get("doc_type", "other"),
        client_name   = result.get("client_name"),
        property_addr = result.get("property_addr"),
        key_date      = result.get("key_date"),
        confidence    = result.get("confidence", "low"),
        flags         = json.dumps(result.get("flags", [])),
        raw_extract   = raw,
        sha256        = file_info["sha256"],
        prompt_ver    = PROMPT_VERSION,
        status        = "pending_review"
    )
    session.add(doc)
    session.commit()
    session.close()

    log_ai_call(
        project        = "01-document-ingestion",
        action         = "extract_and_classify",
        doc_name       = file_info["filename"],
        model          = "claude-sonnet-4-5",
        tokens_in      = tokens_in,
        tokens_out     = tokens_out,
        result_summary = result.get("doc_type", "unknown"),
        pii_present    = True
    )

    return result

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python extractor.py <path-to-pdf>")
        sys.exit(1)
    output = process_document(sys.argv[1])
    print(json.dumps(output, indent=2))
