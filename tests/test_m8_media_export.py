"""M8 regression tests: multimodal chat, knowledge file upload, task export."""

import io
import zipfile


def _minimal_docx(text: str) -> bytes:
    document = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>
<w:p><w:r><w:t>{text}</w:t></w:r></w:p>
</w:body></w:document>"""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", (
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>"
        ))
        archive.writestr("word/document.xml", document)
    return buffer.getvalue()


def test_chat_image_upload_and_preview(client, user_headers):
    chat = client.post(
        "/api/chats",
        json={"title": "图片问答"},
        headers=user_headers,
    ).json()
    chat_id = chat["id"]
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16

    reply = client.post(
        f"/api/chats/{chat_id}/messages/multipart",
        data={"content": "请查看这张图片"},
        files={"images": ("invoice.png", png, "image/png")},
        headers=user_headers,
    )
    assert reply.status_code == 201
    payload = reply.json()
    images = payload["user_message"]["meta"]["images"]
    assert len(images) == 1
    assert images[0]["file_name"] == "invoice.png"
    assert payload["assistant_message"]["content"]

    message_id = payload["user_message"]["id"]
    image_resp = client.get(
        f"/api/chats/{chat_id}/messages/{message_id}/image/0",
        headers=user_headers,
    )
    assert image_resp.status_code == 200
    assert image_resp.content.startswith(b"\x89PNG")

    messages = client.get(
        f"/api/chats/{chat_id}/messages",
        headers=user_headers,
    ).json()["messages"]
    assert messages[0]["meta"]["images"][0]["file_name"] == "invoice.png"


def test_chat_image_rejects_unsupported_type(client, user_headers):
    chat = client.post(
        "/api/chats",
        json={"title": "非法图片"},
        headers=user_headers,
    ).json()
    reply = client.post(
        f"/api/chats/{chat['id']}/messages/multipart",
        data={"content": "上传文件"},
        files={"images": ("note.txt", b"hello", "text/plain")},
        headers=user_headers,
    )
    assert reply.status_code == 400


def test_knowledge_file_upload_and_download(client, user_headers):
    content = "工资拖欠仲裁时效为一年。".encode("utf-8")
    resp = client.post(
        "/api/team/knowledge/upload",
        data={
            "title": "劳动时效指引",
            "category": "办案指引",
            "tags": "劳动,时效",
            "status": "published",
        },
        files={"file": ("guide.md", content, "text/markdown")},
        headers=user_headers,
    )
    assert resp.status_code == 201
    article = resp.json()["article"]
    assert article["file_name"] == "guide.md"
    assert "仲裁时效" in article["content"]
    assert article["tags"] == ["劳动", "时效"]

    download = client.get(
        f"/api/team/knowledge/{article['id']}/file",
        headers=user_headers,
    )
    assert download.status_code == 200
    assert download.content == content

    listing = client.get("/api/team/knowledge", headers=user_headers).json()["articles"]
    assert any(
        item["id"] == article["id"] and item["file_name"] == "guide.md"
        for item in listing
    )


def test_knowledge_docx_text_extraction(client, user_headers):
    docx = _minimal_docx("法院口径：加班费基数按劳动合同约定计算")
    resp = client.post(
        "/api/team/knowledge/upload",
        data={"title": "加班费口径", "category": "法院口径"},
        files={"file": ("basis.docx", docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=user_headers,
    )
    assert resp.status_code == 201
    article = resp.json()["article"]
    assert article["file_type"] == ".docx"
    assert "加班费基数" in article["content"]


def test_knowledge_attach_file_to_existing(client, user_headers):
    created = client.post(
        "/api/team/knowledge",
        json={"title": "待补充条目", "content": "", "category": "其他"},
        headers=user_headers,
    ).json()["article"]
    resp = client.post(
        f"/api/team/knowledge/{created['id']}/file",
        files={"file": ("note.txt", "法院口径：主张时效中断需保留催告记录".encode("utf-8"), "text/plain")},
        headers=user_headers,
    )
    assert resp.status_code == 200
    article = resp.json()["article"]
    assert article["file_name"] == "note.txt"
    assert "催告记录" in article["content"]


def test_team_task_export(client, user_headers):
    task = client.post(
        "/api/team/tasks",
        json={"title": "整理证据清单", "description": "完成证据编号与核对"},
        headers=user_headers,
    ).json()["task"]
    complete = client.post(
        f"/api/team/tasks/{task['id']}/complete",
        headers=user_headers,
    )
    assert complete.status_code == 200
    comment = client.post(
        f"/api/team/tasks/{task['id']}/comments",
        json={"content": "已核对原件"},
        headers=user_headers,
    )
    assert comment.status_code == 201

    resp = client.post(
        f"/api/team/tasks/{task['id']}/export",
        headers=user_headers,
    )
    assert resp.status_code == 200
    content = resp.json()["content"]
    assert "整理证据清单" in content
    assert "已完成" in content
    assert "已核对原件" in content
