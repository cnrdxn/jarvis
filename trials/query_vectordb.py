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

def print_memories_by_similarity(query, collection, model, top_k=None):
    # check if database is empty
    total = collection.count()
    if total == 0:
        print("No memories stored in database.")
        return
    
    # if no top_k specified, return all entries
    if top_k is None:
        top_k = total
    
    # turn the query into an embedding to allow for searching the db
    query_embedding = model.encode(query)
    # search the db
    results = collection.query(query_embeddings=[query_embedding], n_results=min(top_k, total), include=["documents", "distances"])

    # pull the docs and distances, then sort by similarity (lower distance = more similar)
    docs = results["documents"][0]
    distances = results["distances"][0]
    sorted_results = sorted(zip(docs, distances), key=lambda x: x[1])

    print(f"\nQuery: '{query}'")
    print(f"Results (sorted by similarity, {len(sorted_results)} of {total} total entries):")
    print("=" * 70)
    for i, (doc, distance) in enumerate(sorted_results, 1):
        similarity_score = 1 - distance  # convert distance to similarity (higher = more similar)
        print(f"{i}. \"{doc}\"")
        print(f"   Similarity: {similarity_score:.4f} (Distance: {distance:.4f})")
        print()

def main():
    # get the collection and the model
    collection = get_chroma_collection()
    model = get_embedding_model()
    print("Memory DB ready")
    
    # show total entries available
    total = collection.count()
    print(f"Database contains {total} entries")
    
    while True:
        try:
            # get user query
            query = input("\nEnter search query (or 'quit' to exit): ")
            
            if query.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            
            if query.strip():  # only search for non-empty queries
                print_memories_by_similarity(query, collection=collection, model=model)
            else:
                print("Please enter a search query.")
                
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break

if __name__ == "__main__":
    main()