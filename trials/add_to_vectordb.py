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
    # add it to the db
    collection.add(
        documents=[text],
        ids=[f"id_{collection.count()}"],  # simple auto-id
        embeddings=[embedding]
    )
    print(f"Added memory: '{text}'")

def print_all_memories(collection):
    # check to see if any memories exist
    total = collection.count()
    if total == 0:
        print("No memories stored.")
        return

    # get all the documents
    results = collection.get(include=["documents"])
    docs = results["documents"]

    print(f"\nAll entries in the database ({total} total):")
    print("-" * 50)
    for i, doc in enumerate(docs, 1):
        print(f"{i}. {doc}")
    print("-" * 50)

def main():
    # get the collection and the model
    collection = get_chroma_collection()
    model = get_embedding_model()
    print("Memory DB ready")
    
    # show initial state
    print_all_memories(collection)
    
    while True:
        try:
            # get user input
            text = input("\nEnter text to add to database (or 'quit' to exit): ")
            
            if text.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            
            if text.strip():  # only add non-empty text
                add_to_db(text, collection=collection, model=model)
                print_all_memories(collection)
            else:
                print("Please enter some text.")
                
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break

if __name__ == "__main__":
    main()