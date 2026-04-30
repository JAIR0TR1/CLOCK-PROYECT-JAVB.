# models/linked_structures.py
class Node:
    """Standard Node for Doubly Linked List."""
    def __init__(self, data):
        self.data = data
        self.next = None
        self.prev = None

class DoublyLinkedList:
    """Circular Doubly Linked List for Playlist management."""
    def __init__(self):
        self.head = None
        self.tail = None
        self.current = None

    def append(self, data):
        new_node = Node(data)
        if not self.head:
            self.head = new_node
            self.tail = new_node
            self.current = self.head
            # Make the first node circular
            self.head.next = self.head
            self.head.prev = self.head
        else:
            new_node.prev = self.tail
            self.tail.next = new_node
            self.tail = new_node
            # Keep it circular
            self.tail.next = self.head
            self.head.prev = self.tail
        return new_node

    def get_next(self):
        if self.current:
            self.current = self.current.next
        return self.current

    def get_prev(self):
        if self.current:
            self.current = self.current.prev
        return self.current
