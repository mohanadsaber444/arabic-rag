from app.domain.models import Document, DocumentStatus
from app.infrastructure.sqlite_repo import SqliteDocumentRepo


def make_doc(doc_id: str, status: DocumentStatus) -> Document:
    return Document(
        id=doc_id, collection="c", filename=f"{doc_id}.txt", content_hash=doc_id, status=status
    )


def test_stuck_documents_become_failed(tmp_path):
    repo = SqliteDocumentRepo(tmp_path / "t.db")
    repo.add(make_doc("a", DocumentStatus.PROCESSING))
    repo.add(make_doc("b", DocumentStatus.READY))
    assert repo.fail_stuck_processing("interrupted") == 1
    assert repo.get("a").status == DocumentStatus.FAILED
    assert repo.get("a").error == "interrupted"
    assert repo.get("b").status == DocumentStatus.READY


def test_nothing_to_recover_returns_zero(tmp_path):
    repo = SqliteDocumentRepo(tmp_path / "t.db")
    repo.add(make_doc("b", DocumentStatus.READY))
    assert repo.fail_stuck_processing("x") == 0
