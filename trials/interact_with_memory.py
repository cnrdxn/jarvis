import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from classes.MemoryClass import Memory

def add_memory():
    """Interactive function to add a memory"""
    memory_content = input("Enter memory to add: ").strip()
    if not memory_content:
        print("Cannot add empty memory.")
        return False
    
    success = memory.add(memory_content)
    if success:
        print(f"Memory added successfully. Total memories: {memory.get_memory_count()}")
    return success

def drop_memory():
    """Interactive function to drop a memory"""
    print("\nCurrent memories:")
    results = memory.search_memories("", top_k=20)  # Get recent memories
    
    if not results:
        print("No memories found.")
        return False
    
    for i, result in enumerate(results, 1):
        print(f"{i}. ID: {result['id']}")
        print(f"   Content: \"{result['content'][:100]}{'...' if len(result['content']) > 100 else ''}\"")
        print()
    
    choice = input("Enter memory ID or exact content to delete (or 'cancel'): ").strip()
    
    if choice.lower() == 'cancel':
        print("Operation cancelled.")
        return False
    
    success = memory.drop(choice)
    if success:
        print(f"Memory deleted successfully. Total memories: {memory.get_memory_count()}")
    return success

def get_relevant_memories():
    """Interactive function to retrieve relevant memories"""
    query = input("Enter query to find relevant memories: ").strip()
    if not query:
        print("Cannot search with empty query.")
        return
    
    result = memory.retrieve_relevant_memories(query)
    
    if result:
        print(f"\n{result}")
    else:
        print("\nNo relevant memories found above threshold.")
    
    # Also show detailed results for debugging
    detailed = memory.search_memories(query, top_k=10)
    if detailed:
        print(f"\nDetailed results (top 10, threshold={memory.similarity_threshold}):")
        print("=" * 70)
        for i, result in enumerate(detailed, 1):
            status = "✓ ABOVE THRESHOLD" if result['similarity'] >= memory.similarity_threshold else "✗ BELOW THRESHOLD"
            print(f"{i}. {status}")
            print(f"   Similarity: {result['similarity']:.4f}")
            print(f"   Content: \"{result['content'][:80]}{'...' if len(result['content']) > 80 else ''}\"")
            print()

def show_stats():
    """Show memory database statistics"""
    count = memory.get_memory_count()
    print(f"\nMemory Database Statistics:")
    print(f"Total memories: {count}")
    print(f"Similarity threshold: {memory.similarity_threshold}")
    print(f"Database path: {memory.db_path}")

def main():
    print("Memory Interaction Tool")
    print("=" * 50)
    show_stats()
    
    while True:
        print("\nOptions:")
        print("1. Add memory")
        print("2. Drop memory")
        print("3. Get relevant memories")
        print("4. Show statistics")
        print("5. Quit")
        
        choice = input("\nEnter choice (1-5): ").strip()
        
        if choice == '1':
            add_memory()
        elif choice == '2':
            drop_memory()
        elif choice == '3':
            get_relevant_memories()
        elif choice == '4':
            show_stats()
        elif choice == '5':
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please enter 1-5.")

if __name__ == "__main__":
    # Initialize memory class
    memory = Memory()
    main()