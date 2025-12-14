"""
MongoDB connection and image storage service
"""
from pymongo import MongoClient
from gridfs import GridFS
from bson import ObjectId
from typing import Optional, BinaryIO, List, Dict, Any
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# MongoDB connection with error handling
MONGO_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.getenv("MONGODB_DB_NAME", "government_db")

# Initialize MongoDB client with error handling
mongo_client = None
mongo_db = None
gridfs = None
MONGO_AVAILABLE = False

try:
    mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    # Test connection
    mongo_client.server_info()
    mongo_db = mongo_client[MONGO_DB_NAME]
    gridfs = GridFS(mongo_db, collection="images")
    MONGO_AVAILABLE = True
    print("✓ MongoDB connected successfully")
except Exception as e:
    print(f"⚠ MongoDB connection failed: {e}")
    print("⚠ Application will continue without MongoDB. Images will be stored locally only.")
    MONGO_AVAILABLE = False


def save_image_to_mongodb(image_data: bytes, filename: str, user_id: int, image_type: str, metadata: dict = None) -> Optional[str]:
    """
    Save image to MongoDB GridFS (optimized for ticket images)
    
    Args:
        image_data: Binary image data
        filename: Original filename
        user_id: User ID from PostgreSQL (required for user-based storage)
        image_type: Type of image ('registration', 'certificate', 'aadhar', 'train_ticket')
        metadata: Additional metadata dict
    
    Returns:
        MongoDB file_id (ObjectId as string) or None if MongoDB unavailable
    """
    if not MONGO_AVAILABLE or not gridfs:
        print(f"⚠ MongoDB not available. Image {filename} not saved to MongoDB.")
        return None
    
    if not image_data or len(image_data) == 0:
        print(f"⚠ Empty image data provided for {filename}, skipping save")
        return None
    
    # Allow system images with user_id=0 or None if explicitly handled, 
    # but generally we want user_id. For books/system assets, we use user_id=0.
    final_user_id = user_id if user_id is not None else 0
    
    try:
        # Build metadata with user_id as primary identifier
        metadata_dict = {
            "user_id": final_user_id,  # Primary identifier for user-based queries
            "image_type": image_type,
            "filename": filename,
            "saved_at": datetime.now().isoformat(),
            **(metadata or {})
        }
        
        # Save to GridFS with user_id in metadata
        file_id = gridfs.put(
            image_data,
            filename=filename,
            metadata=metadata_dict
        )
        
        if file_id:
            print(f"✓ Image saved to MongoDB GridFS: {filename} (user_id: {user_id}, file_id: {file_id}, size: {len(image_data)} bytes)")
            return str(file_id)
        else:
            print(f"⚠ GridFS.put returned None for {filename}")
            return None
            
    except Exception as e:
        print(f"⚠ Error saving image to MongoDB: {e}")
        import traceback
        traceback.print_exc()
        return None


def get_image_from_mongodb(file_id: str) -> Optional[bytes]:
    """
    Retrieve image from MongoDB GridFS by file_id
    
    Args:
        file_id: MongoDB file_id (ObjectId string)
    
    Returns:
        Image binary data or None if not found
    """
    if not MONGO_AVAILABLE or not gridfs:
        return None
    
    try:
        file_obj = gridfs.get(ObjectId(file_id))
        return file_obj.read()
    except Exception as e:
        print(f"⚠ Error retrieving image from MongoDB: {e}")
        return None


def get_image_metadata(file_id: str) -> Optional[dict]:
    """
    Get metadata for an image stored in MongoDB
    
    Args:
        file_id: MongoDB file_id (ObjectId string)
    
    Returns:
        Metadata dict or None if not found
    """
    try:
        file_obj = gridfs.get(ObjectId(file_id))
        return {
            "filename": file_obj.filename,
            "metadata": file_obj.metadata,
            "length": file_obj.length,
            "upload_date": file_obj.upload_date
        }
    except Exception as e:
        print(f"Error retrieving metadata: {e}")
        return None


def get_user_images(user_id: int, image_type: Optional[str] = None) -> list:
    """
    Get all images for a user from MongoDB
    
    Args:
        user_id: User ID from PostgreSQL
        image_type: Optional filter by image type
    
    Returns:
        List of image documents
    """
    if not MONGO_AVAILABLE or not gridfs:
        return []
    
    try:
        query = {"metadata.user_id": user_id}
        if image_type:
            query["metadata.image_type"] = image_type
        
        images = []
        for grid_out in gridfs.find(query):
            images.append({
                "file_id": str(grid_out._id),
                "filename": grid_out.filename,
                "metadata": grid_out.metadata,
                "upload_date": grid_out.upload_date
            })
        
        return images
    except Exception as e:
        print(f"⚠ Error retrieving user images from MongoDB: {e}")
        return []


def delete_image_from_mongodb(file_id: str) -> bool:
    """
    Delete image from MongoDB GridFS
    
    Args:
        file_id: MongoDB file_id (ObjectId string)
    
    Returns:
        True if deleted, False otherwise
    """
    try:
        gridfs.delete(ObjectId(file_id))
        return True
    except Exception as e:
        print(f"Error deleting image: {e}")
        return False


def ensure_books_collection() -> bool:
    """
    Ensure the 'books' collection exists (used during startup).
    """
    if not MONGO_AVAILABLE or mongo_db is None:
        return False
    try:
        collections = mongo_db.list_collection_names()
        if "books" not in collections:
            mongo_db.create_collection("books")
        books_collection = mongo_db["books"]
        # Helpful indexes for lookups
        books_collection.create_index("book_name", unique=False)
        books_collection.create_index("name", unique=False)
        return True
    except Exception as exc:
        print(f"⚠ Error ensuring books collection: {exc}")
        return False


def ensure_issues_collection() -> bool:
    """
    Ensure the 'issues' collection exists (used during startup).
    """
    if not MONGO_AVAILABLE or mongo_db is None:
        return False
    try:
        collections = mongo_db.list_collection_names()
        if "issues" not in collections:
            mongo_db.create_collection("issues")
        issues_collection = mongo_db["issues"]
        # Helpful indexes for lookups
        issues_collection.create_index("user_id")  # Index on user_id from PostgreSQL
        issues_collection.create_index("login_id")  # Index on login_id
        issues_collection.create_index("created_at")  # Index on timestamp
        issues_collection.create_index("status")  # Index on status (open/resolved)
        print("✓ Issues collection indexes created")
        return True
    except Exception as exc:
        print(f"⚠ Error ensuring issues collection: {exc}")
        return False


def ensure_ticket_booking_collection() -> bool:
    """
    Ensure the 'ticket_booking' collection exists (used during startup).
    """
    if not MONGO_AVAILABLE or mongo_db is None:
        return False
    try:
        collections = mongo_db.list_collection_names()
        if "ticket_booking" not in collections:
            mongo_db.create_collection("ticket_booking")
        tickets_collection = mongo_db["ticket_booking"]
        # Helpful indexes for lookups
        tickets_collection.create_index("user_id")  # Index on user_id from PostgreSQL
        tickets_collection.create_index("login_id")  # Index on login_id
        tickets_collection.create_index("train_id")  # Index on train_id
        tickets_collection.create_index("booking_date")  # Index on booking date
        tickets_collection.create_index("booking_status")  # Index on booking status
        tickets_collection.create_index("created_at")  # Index on timestamp
        print("✓ Ticket booking collection indexes created")
        return True
    except Exception as exc:
        print(f"⚠ Error ensuring ticket_booking collection: {exc}")
        return False


def save_book_to_mongodb(book_name: str, book_content: str, pages: list, **kwargs) -> Optional[str]:
    """
    Save book text data to MongoDB
    
    Args:
        book_name: Name of the book
        book_content: Full text content of the book
        pages: List of page content (split into pages)
        **kwargs: Additional metadata (birth_date, death_date, roles, etc.)
    
    Returns:
        MongoDB document ID (ObjectId as string) or None if MongoDB unavailable
    """
    if not MONGO_AVAILABLE or mongo_db is None:
        print(f"⚠ MongoDB not available. Book {book_name} not saved to MongoDB.")
        return None
    
    try:
        books_collection = mongo_db["books"]

        # Check if book already exists (support legacy + new schema)
        existing_book = books_collection.find_one({"book_name": book_name}) or books_collection.find_one({"name": book_name})
        
        book_document = {
            "book_name": book_name,
            "name": book_name,  # Ensure 'name' is also set for consistency
            "full_content": book_content,
            "pages": pages,
            "total_pages": len(pages),
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
        
        # Merge additional metadata
        book_document.update(kwargs)
        
        if existing_book:
            # Update existing book
            result = books_collection.update_one(
                {"book_name": book_name},
                {"$set": book_document}
            )
            return str(existing_book["_id"])
        else:
            # Insert new book
            result = books_collection.insert_one(book_document)
            return str(result.inserted_id)
    except Exception as e:
        print(f"⚠ Error saving book to MongoDB: {e}")
        return None


def get_all_books() -> List[Dict[str, Any]]:
    """
    Fetch all book documents from MongoDB.
    """
    if not MONGO_AVAILABLE or mongo_db is None:
        return []
    try:
        books_collection = mongo_db["books"]
        docs = []
        for doc in books_collection.find({}):
            doc["_id"] = str(doc["_id"])
            docs.append(doc)
        return docs
    except Exception as exc:
        print(f"⚠ Error fetching books collection: {exc}")
        return []


def get_book_from_mongodb(book_name: str) -> Optional[dict]:
    """
    Retrieve book data from MongoDB
    
    Args:
        book_name: Name of the book
    
    Returns:
        Book document dict or None if not found
    """
    if not MONGO_AVAILABLE or mongo_db is None:
        return None
    
    try:
        books_collection = mongo_db["books"]
        book = (
            books_collection.find_one({"book_name": book_name})
            or books_collection.find_one({"name": book_name})
        )

        if book:
            # Convert ObjectId to string for JSON serialization
            book["_id"] = str(book["_id"])
            return book
        return None
    except Exception as e:
        print(f"⚠ Error retrieving book from MongoDB: {e}")
        return None


def _extract_pages(book: dict, fallback_count: int = 5) -> List[str]:
    """
    Normalize page data regardless of legacy (pages list) or new (page1..page5) schema.
    """
    if not book:
        return []

    # Preferred: explicit pages array
    pages = book.get("pages")
    if isinstance(pages, list) and pages:
        return pages

    normalized = []
    for idx in range(1, fallback_count + 1):
        key = f"page{idx}"
        normalized.append(book.get(key, ""))
    return normalized


def get_book_page(book_name: str, page_number: int) -> Optional[dict]:
    """
    Get a specific page from a book
    
    Args:
        book_name: Name of the book
        page_number: Page number (1-indexed)
    
    Returns:
        Dict with page content and metadata or None if not found
    """
    book = get_book_from_mongodb(book_name)
    if not book:
        return None

    pages = _extract_pages(book)
    total_pages = len(pages) if pages else 0
    if 1 <= page_number <= total_pages:
        return {
            "book_name": book.get("book_name") or book.get("name") or book_name,
            "page_number": page_number,
            "total_pages": total_pages,
            "content": pages[page_number - 1] or ""
        }
    return None


def save_issue_to_mongodb(user_query: str, ai_responses: List[str], conversation_history: List[Dict[str, str]], login_id: str, user_id: int) -> Optional[str]:
    """
    Save user issue conversation to MongoDB issues collection
    
    Args:
        user_query: The main user query/issue
        ai_responses: List of AI responses (one by one)
        conversation_history: Full conversation history with roles
        login_id: User login ID
        user_id: User ID from PostgreSQL database
    
    Returns:
        MongoDB document ID (ObjectId as string) or None if MongoDB unavailable
    """
    if not MONGO_AVAILABLE or mongo_db is None:
        print(f"⚠ MongoDB not available. Issue not saved to MongoDB.")
        return None
    
    try:
        issues_collection = mongo_db["issues"]
        
        # Check if user said thank you to determine status
        last_user_message = ""
        if conversation_history:
            for msg in reversed(conversation_history):
                if msg.get("role") == "user":
                    last_user_message = msg.get("content", "").lower()
                    break
        
        thank_you_keywords = ['thank you', 'thanks', 'thankyou', 'thank', 'நன்றி']
        is_resolved = any(keyword in last_user_message for keyword in thank_you_keywords)
        
        issue_document = {
            "user_id": user_id,  # Save user_id from PostgreSQL
            "login_id": login_id,  # Save login_id
            "user_query": user_query,  # Save the main user query
            "ai_responses": ai_responses,  # Save all AI responses
            "conversation_history": conversation_history,  # Save full conversation
            "created_at": datetime.now(),
            "status": "resolved" if is_resolved else "open"  # Set status based on thank you
        }
        
        result = issues_collection.insert_one(issue_document)
        print(f"✓ Issue saved to MongoDB with ID: {result.inserted_id}")
        print(f"  - user_id: {user_id}")
        print(f"  - login_id: {login_id}")
        print(f"  - user_query: {user_query[:50]}...")
        print(f"  - status: {issue_document['status']}")
        return str(result.inserted_id)
    except Exception as e:
        print(f"⚠ Error saving issue to MongoDB: {e}")
        import traceback
        traceback.print_exc()
        return None


def save_train_ticket_to_mongodb(ticket_data: dict, user_id: int, login_id: str = None) -> Optional[str]:
    """
    Save train ticket data to MongoDB ticket_booking collection (optimized - only ticket data)
    
    Args:
        ticket_data: Dictionary containing ticket details (train_id, passengers, booking_date, etc.)
        user_id: User ID from PostgreSQL (required for reference)
        login_id: User login ID (optional, for backward compatibility)
    
    Returns:
        MongoDB document ID (ObjectId as string) or None if MongoDB unavailable
    """
    if not MONGO_AVAILABLE or mongo_db is None:
        return None  # Silent fail - non-critical
    
    try:
        tickets_collection = mongo_db["ticket_booking"]
        
        # Optimized: Only save essential ticket data, reference user by user_id
        ticket_document = {
            "user_id": user_id,  # Primary reference
            "family_data_id": ticket_data.get("family_data_id"),
            "user_data_id": ticket_data.get("user_data_id"),
            "payment_id": ticket_data.get("payment_id"),
            "train_id": ticket_data.get("train_id"),
            "train_name": ticket_data.get("train_name"),
            "place": ticket_data.get("place"),
            "reach_name": ticket_data.get("reach_name"),
            "move_time": ticket_data.get("move_time"),
            "reach_time": ticket_data.get("reach_time"),
            "booking_date": ticket_data.get("booking_date"),
            "seat_class": ticket_data.get("seat_class"),
            "seat_numbers": ticket_data.get("seat_numbers", []),
            "passengers": ticket_data.get("passengers", []),
            "total_amount": ticket_data.get("total_amount"),
            "booking_status": ticket_data.get("booking_status", "pending_payment"),
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
        
        # Add login_id only if provided (for backward compatibility)
        if login_id:
            ticket_document["login_id"] = login_id
        
        result = tickets_collection.insert_one(ticket_document)
        return str(result.inserted_id)
    except Exception as e:
        print(f"⚠ Error saving train ticket to MongoDB: {e}")
        return None


def get_train_ticket_from_mongodb(ticket_id: str) -> Optional[dict]:
    """
    Retrieve train ticket from MongoDB by ticket_id
    
    Args:
        ticket_id: MongoDB document ID (ObjectId string)
    
    Returns:
        Ticket document dict or None if not found
    """
    if not MONGO_AVAILABLE or mongo_db is None:
        return None
    
    try:
        tickets_collection = mongo_db["ticket_booking"]
        ticket = tickets_collection.find_one({"_id": ObjectId(ticket_id)})
        
        if ticket:
            ticket["_id"] = str(ticket["_id"])
            return ticket
        return None
    except Exception as e:
        print(f"⚠ Error retrieving train ticket from MongoDB: {e}")
        return None


def get_user_train_tickets(user_id: int, login_id: str = None) -> list:
    """
    Get all train tickets for a user from MongoDB
    
    Args:
        user_id: User ID from PostgreSQL
        login_id: Optional login_id for additional filtering
    
    Returns:
        List of ticket documents
    """
    if not MONGO_AVAILABLE or mongo_db is None:
        return []
    
    try:
        tickets_collection = mongo_db["ticket_booking"]
        query = {"user_id": user_id}
        if login_id:
            query["login_id"] = login_id
        
        tickets = []
        for ticket in tickets_collection.find(query).sort("created_at", -1):
            ticket["_id"] = str(ticket["_id"])
            tickets.append(ticket)
        
        return tickets
    except Exception as e:
        print(f"⚠ Error retrieving user train tickets from MongoDB: {e}")
        return []

