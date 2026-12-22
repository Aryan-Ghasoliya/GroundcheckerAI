
from core.vectorstore import (
    load_vector_store,
    delete_document_from_vector_store
)

DOCUMENT_ID = "extractor_test_001"

vector_store = load_vector_store()

# Check chunks before deletion

before = vector_store.get(
    where={"document_id": DOCUMENT_ID}
)

print("Chunks before deletion:", len(before["ids"]))

# Delete document

delete_document_from_vector_store(DOCUMENT_ID)

# Check chunks after deletion

after = vector_store.get(
    where={"document_id": DOCUMENT_ID}
)

print("Chunks after deletion:", len(after["ids"]))

if len(after["ids"]) == 0:
    print("TEST PASSED: Document deleted successfully.")

else:
    print("TEST FAILED: Some chunks still exist.")
