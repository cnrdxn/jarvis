import chromadb
from sentence_transformers import SentenceTransformer
import logging
import time

# Suppress unnecessary logging
logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
logging.getLogger("chromadb").setLevel(logging.WARNING)

class Memory:
    def __init__(self, similarity_threshold=0.7):
        self.similarity_threshold = similarity_threshold
        self.db_path = "artifacts/memory_db"
        self.collection_name = "memories"
        
        # Initialize embedding model and database connection for speed
        self._init_model()
        self._init_database()
        
        print(f"[MEMORY] Initialized with similarity threshold: {self.similarity_threshold}")
        print(f"[MEMORY] Database contains {self.collection.count()} memories")

    def _init_model(self):
        """Initialize the embedding model with CUDA if available"""
        try:
            self.model = SentenceTransformer("all-MiniLM-L6-v2", device="cuda")
            print("[MEMORY] Embedding model loaded on CUDA")
        except:
            self.model = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
            print("[MEMORY] Embedding model loaded on CPU")

    def _init_database(self):
        """Initialize ChromaDB client and collection"""
        self.client = chromadb.PersistentClient(path=self.db_path)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name, 
            metadata={"hnsw:space": "cosine"}
        )

    def retrieve_relevant_memories(self, prompt):
        """
        Retrieve memories above similarity threshold with "RELEVANT MEMORIES: " prefix
        Returns empty string if no relevant memories found
        """
        if self.collection.count() == 0:
            return ""
        
        # Generate embedding for the prompt
        query_embedding = self.model.encode(prompt)
        
        # Query the database - get more results than we might need
        max_results = min(50, self.collection.count())
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=max_results,
            include=["documents", "distances"]
        )
        
        # Filter by similarity threshold
        relevant_memories = []
        documents = results["documents"][0]
        distances = results["distances"][0]
        
        for doc, distance in zip(documents, distances):
            similarity_score = 1 - distance
            if similarity_score >= self.similarity_threshold:
                relevant_memories.append(doc)
        
        if relevant_memories:
            return "RELEVANT MEMORIES: " + ", ".join(relevant_memories)
        else:
            return ""

    def add(self, memory_string):
        """Add a new memory to the database"""
        if not memory_string.strip():
            print("[MEMORY] Cannot add empty memory")
            return False
        
        try:
            # Generate unique ID
            memory_id = f"memory_{int(time.time() * 1000)}_{self.collection.count()}"
            
            # Add to collection
            self.collection.add(
                documents=[memory_string.strip()],
                ids=[memory_id]
            )
            
            print(f"[MEMORY] Added memory: '{memory_string[:50]}{'...' if len(memory_string) > 50 else ''}'")
            return True
            
        except Exception as e:
            print(f"[MEMORY] Error adding memory: {e}")
            return False

    def drop(self, memory_identifier):
        """
        Remove memory by ID or by exact string match
        Returns True if successful, False if not found
        """
        try:
            # First try as ID
            try:
                self.collection.delete(ids=[memory_identifier])
                print(f"[MEMORY] Deleted memory with ID: {memory_identifier}")
                return True
            except:
                pass
            
            # If ID deletion failed, try to find by exact string match
            all_data = self.collection.get()
            all_ids = all_data["ids"]
            all_documents = all_data["documents"]
            
            for memory_id, document in zip(all_ids, all_documents):
                if document == memory_identifier:
                    self.collection.delete(ids=[memory_id])
                    print(f"[MEMORY] Deleted memory: '{document[:50]}{'...' if len(document) > 50 else ''}'")
                    return True
            
            print(f"[MEMORY] Memory not found: '{memory_identifier[:50]}{'...' if len(memory_identifier) > 50 else ''}'")
            return False
            
        except Exception as e:
            print(f"[MEMORY] Error deleting memory: {e}")
            return False

    def get_memory_count(self):
        """Get total number of stored memories"""
        return self.collection.count()

    def clear_all_memories(self):
        """Clear all memories from the database (use with caution)"""
        try:
            all_data = self.collection.get()
            all_ids = all_data["ids"]
            
            if all_ids:
                self.collection.delete(ids=all_ids)
                print(f"[MEMORY] Cleared {len(all_ids)} memories")
                return True
            else:
                print("[MEMORY] No memories to clear")
                return True
                
        except Exception as e:
            print(f"[MEMORY] Error clearing memories: {e}")
            return False

    def search_memories(self, query, top_k=10):
        """
        Search memories and return detailed results with similarity scores
        For debugging and manual review purposes
        """
        if self.collection.count() == 0:
            return []
        
        query_embedding = self.model.encode(query)
        max_results = min(top_k, self.collection.count())
        
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=max_results,
            include=["documents", "distances"]
        )
        
        # Get IDs separately
        all_data = self.collection.get()
        id_to_doc = {doc: id_ for id_, doc in zip(all_data["ids"], all_data["documents"])}
        
        # Format results with similarity scores
        formatted_results = []
        documents = results["documents"][0]
        distances = results["distances"][0]
        
        for doc, distance in zip(documents, distances):
            similarity_score = 1 - distance
            memory_id = id_to_doc.get(doc, "unknown")
            formatted_results.append({
                "id": memory_id,
                "content": doc,
                "similarity": similarity_score,
                "distance": distance
            })
        
        # Sort by similarity (highest first)
        formatted_results.sort(key=lambda x: x["similarity"], reverse=True)
        return formatted_results