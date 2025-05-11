import chromadb
from sentence_transformers import SentenceTransformer

DB_PATH = "artifacts/memory_db"
COLLECTION_NAME = "memories"

def get_chroma_collection():
    # create the client to interact with the vector db
    client = chromadb.PersistentClient(path=DB_PATH)
    # get the db, using cosine distance (better for text)
    return client.get_or_create_collection(name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"})

def get_embedding_model():
    # the model used to encode the vectors and put them in the db
    return SentenceTransformer("all-MiniLM-L6-v2", device="cuda")

def add_to_db(text, collection, model):
    # encode the text into a np array representing a vector
    embedding = model.encode(text)
    # add it to the db with: 
    # - the text as the document (the actual thing being stored)
    # - the id being whatever number the document is (idrk why i use an id)
    # - embedding is the vector to search on
    collection.add(
        documents=[text],
        ids=[f"id_{collection.count()}"],  # simple auto-id
        embeddings=[embedding]
    )
    print(f"Added memory: '{text}'")

def print_memories_by_similarity(query, collection, model, top_k=10):
    # turn the query into an embedding to allow for searching the db
    query_embedding = model.encode(query)
    # search the db
    results = collection.query(query_embeddings=[query_embedding], n_results=top_k, include=["documents", "distances"])

    # pull the docs and distances, then sort it
    docs = results["documents"][0]
    distances = results["distances"][0]
    sorted_results = sorted(zip(docs, distances), key=lambda x: x[1])

    print("\nTop results (sorted): ")
    for i in sorted_results:
        print(f"\"{i[0]}\" (Distance: {i[1]})")

def print_all_memories(collection):
    # check to see if any memories exist
    total = collection.count()
    if total == 0:
        print("No memories stored.")
        return

    # get all the documents
    results = collection.get(include=["documents"])
    docs = results["documents"]

    print(f"\nAll entries in the database: {total}\n")
    for i in docs:
        print(i)

def main():
    # get the collection and the model
    collection = get_chroma_collection()
    model = get_embedding_model()
    print("\nMemory DB ready")

    # # uncomment to enter something in the database
    # txt = input("enter something into the database: ")
    # add_to_db(txt, collection=collection, model=model)
    # print("\n updated list of memories:")
    # print_all_memories(collection)

    # uncomment to search for something in the database
    txt = input("search for something in the database: ")
    print_memories_by_similarity(txt, collection=collection, model=model)


if __name__ == "__main__":
    main()

