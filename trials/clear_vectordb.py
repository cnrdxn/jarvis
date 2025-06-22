import chromadb

DB_PATH = "artifacts/memory_db"
COLLECTION_NAME = "memories"

def review_memories():
    # create the client to interact with the vector db
    client = chromadb.PersistentClient(path=DB_PATH)
    
    try:
        # get the collection
        collection = client.get_collection(name=COLLECTION_NAME)
        
        # check current count
        count_before = collection.count()
        print(f"Current entries: {count_before}")
        
        if count_before == 0:
            print("Database is already empty.")
            return
            
        # get all data
        all_data = collection.get()
        all_ids = all_data["ids"]
        all_documents = all_data["documents"]
        
        deleted_count = 0
        kept_count = 0
        
        print("\nReviewing memories one by one...")
        print("Commands: 'k' = keep, 'd' = delete, 'q' = quit")
        print("=" * 50)
        
        # iterate through each memory
        for i, (memory_id, document) in enumerate(zip(all_ids, all_documents), 1):
            print(f"\nMemory {i}/{len(all_ids)}:")
            print(f"ID: {memory_id}")
            print(f"Content: \"{document}\"")
            
            while True:
                choice = input("Keep (k) or Delete (d)? [k/d/q]: ").lower().strip()
                
                if choice == 'q':
                    print("Quitting review process...")
                    break
                elif choice == 'k':
                    kept_count += 1
                    print(f"✓ Keeping memory {i}")
                    break
                elif choice == 'd':
                    collection.delete(ids=[memory_id])
                    deleted_count += 1
                    print(f"✗ Deleted memory {i}")
                    break
                else:
                    print("Please enter 'k', 'd', or 'q'")
            
            if choice == 'q':
                break
        
        # final summary
        count_after = collection.count()
        print(f"\n" + "=" * 50)
        print(f"Review complete!")
        print(f"Entries before: {count_before}")
        print(f"Entries after: {count_after}")
        print(f"Kept: {kept_count}")
        print(f"Deleted: {deleted_count}")
        
    except Exception as e:
        print(f"Error: {e}")
        print("Collection may not exist yet.")

if __name__ == "__main__":
    review_memories()