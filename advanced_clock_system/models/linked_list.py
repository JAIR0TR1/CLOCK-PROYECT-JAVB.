# models/linked_list.py
from typing import Any, Optional

class Node:
    """
    Represents a single element in the Doubly Linked List.
    Holds references to the next and previous nodes.
    """
    def __init__(self, data: Any):
        self.data: Any = data
        self.next: Optional['Node'] = None
        self.prev: Optional['Node'] = None


class CircularDoublyLinkedList:
    """
    A robust Circular Doubly Linked List implementation for managing the playlist.
    Ensures O(1) appending and circular navigation (O(1) next/prev).
    """
    def __init__(self):
        self.head: Optional[Node] = None
        self.tail: Optional[Node] = None
        self.current: Optional[Node] = None
        self.size: int = 0

    def append(self, data: Any) -> Node:
        """Adds a new element to the end of the circular list."""
        new_node = Node(data)
        if not self.head:
            self.head = new_node
            self.tail = new_node
            self.current = self.head
            # Self-reference for circularity in single-node list
            self.head.next = self.head
            self.head.prev = self.head
        else:
            new_node.prev = self.tail
            new_node.next = self.head
            self.tail.next = new_node
            self.head.prev = new_node
            self.tail = new_node
        
        self.size += 1
        return new_node

    def move_next(self) -> Optional[Any]:
        """Moves the current pointer to the next node and returns its data."""
        if self.current:
            self.current = self.current.next
            return self.current.data
        return None

    def move_prev(self) -> Optional[Any]:
        """Moves the current pointer to the previous node and returns its data."""
        if self.current:
            self.current = self.current.prev
            return self.current.data
        return None

    def get_current_data(self) -> Optional[Any]:
        """Returns the data of the current node."""
        return self.current.data if self.current else None

    def to_list(self) -> list:
        """Converts the circular structure to a standard Python list for persistence."""
        result = []
        if not self.head:
            return result
        
        temp = self.head
        while True:
            result.append(temp.data)
            temp = temp.next
            if temp == self.head:
                break
        return result

    def remove_current(self) -> bool:
        """Removes the current node from the circular list and moves current to next.

        Returns True if a node was removed, False if the list was empty.
        """
        if not self.current:
            return False

        node = self.current

        if self.size == 1:
            # Single node becomes empty
            self.head = None
            self.tail = None
            self.current = None
            self.size = 0
            return True

        # Link neighbors
        prev_node = node.prev
        next_node = node.next
        prev_node.next = next_node
        next_node.prev = prev_node

        # Update head/tail if needed
        if node == self.head:
            self.head = next_node
        if node == self.tail:
            self.tail = prev_node

        # Move current pointer to next node
        self.current = next_node
        self.size -= 1
        return True
