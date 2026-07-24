import os
import json
import tempfile
import re
import math
from collections import Counter
from pypdf import PdfReader

DATA_FILE = 'D:/code/ai_chat_app/chunks_data.json'

def _load_chunks():
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def _save_chunks(chunks):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

def extract_text_from_pdf(file_bytes):
    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as f:
        f.write(file_bytes)
        temp_path = f.name
    reader = PdfReader(temp_path)
    text = ''
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + '\n'
    os.unlink(temp_path)
    return text

def chunk_text(text, chunk_size=500, overlap=50):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return chunks

def _tokenize(text):
    text = text.lower()
    words = re.findall(r'[a-z]+|\d+', text)
    chars = [c for c in text if '\u4e00' <= c <= '\u9fff']
    return set(words + chars)

def add_document(file_bytes, filename):
    text = extract_text_from_pdf(file_bytes)
    if not text.strip():
        return 0
    chunks = chunk_text(text)
    if not chunks:
        return 0
    chunks_data = _load_chunks()
    for i, chunk in enumerate(chunks):
        chunks_data.append({
            'filename': filename,
            'chunk_index': i,
            'text': chunk,
        })
    _save_chunks(chunks_data)
    return len(chunks)

def search_documents(query, top_k=3):
    if not query:
        return []
    chunks_data = _load_chunks()
    if not chunks_data:
        return []

    query_tokens = _tokenize(query)
    if not query_tokens:
        return [c['text'] for c in chunks_data[:top_k]]

    scored = []
    for chunk in chunks_data:
        chunk_tokens = _tokenize(chunk['text'])
        overlap = len(query_tokens & chunk_tokens)
        if overlap > 0:
            tf = overlap / max(1, len(chunk_tokens))
            idf = math.log((len(chunks_data) + 1) / max(1, overlap + 1)) + 1
            score = tf * idf
        else:
            score = 0
        scored.append((score, chunk['text']))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [text for score, text in scored[:top_k] if score > 0]

def get_document_list():
    chunks_data = _load_chunks()
    filenames = set(c['filename'] for c in chunks_data)
    return sorted(filenames)

def delete_document(filename):
    chunks_data = _load_chunks()
    chunks_data = [c for c in chunks_data if c['filename'] != filename]
    _save_chunks(chunks_data)
