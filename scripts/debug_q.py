import sys

from app.container import get_container
from app.retrieval.context import build_context

collection, question = sys.argv[1], sys.argv[2]
c = get_container()
hits = c.retriever.retrieve(collection, question)
context, used = build_context(hits)
print("--- retrieved (rank, file, page, score | start of text)")
for i, h in enumerate(hits, 1):
    print(
        i,
        h.chunk.filename,
        "p",
        h.chunk.page,
        round(h.score, 3),
        "|",
        h.chunk.text[:110].replace("\n", " "),
    )
print("--- order sent to the model")
for i, h in enumerate(used, 1):
    print(f"[{i}]", h.chunk.filename, "p", h.chunk.page)
answer = c.answer.execute(collection, question)
print(f"--- answer (grounded={answer.grounded})")
print(answer.text)
