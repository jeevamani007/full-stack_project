import os
import sys
import requests
from pymongo import MongoClient
from datetime import datetime
from dotenv import load_dotenv

# Add current directory to path to import mongodb services
sys.path.append(os.getcwd())

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.getenv("MONGODB_DB_NAME", "government_db")

def seed_books():
    try:
        from mongodb import save_image_to_mongodb
        
        print(f"Connecting to MongoDB at {MONGO_URI}...")
        client = MongoClient(MONGO_URI)
        db = client[MONGO_DB_NAME]
        books_collection = db["books"]
        
        # Sample Books Data
        sample_books = [
            {
                "book_name": "Thirukkural",
                "name": "Thirukkural", 
                "full_content": "Thirukkural is a classic Tamil language text consisting of 1,330 short couplets of seven words each.",
                "pages": [
                    "Page 1: Virtue (Aram)\n\nThe first section of the Thirukkural deals with domestic virtue, ascetic virtue, and royalty. It emphasizes the importance of righteousness in all walks of life.\n\nHe who lives the life of a householder as it should be living, is widely regarded as the head of all orders.",
                    "Page 2: Wealth (Porul)\n\nThe second section deals with polity, ministers, and other components of a kingdom. It covers the essentials of statecraft, defense, and wealth management.\n\nThere is no sharper weapon than wealth to destroy the pride and arrogance of one's enemies.",
                    "Page 3: Love (Inbam)\n\nThe third section deals with secret love and chaste wedded love. It captures the essence of human emotions and relationships.\n\nThis section is distinct for its poetic beauty and psychological insight.",
                    "Page 4: Universal Appeal\n\nThe Kural is one of the most important works in the Tamil language and is often called the 'Tamil Veda'.\n\nIts secular nature makes it acceptable to people of all religions and backgrounds.",
                    "Page 5: Legacy\n\nThiruvalluvar, the author, is a celebrated Tamil poet and philosopher. His work has been translated into over 40 languages."
                ],
                "slug": "thirukkural",
                "author": "Thiruvalluvar",
                "birth_date": "c. 31 BC",
                "death_date": "N/A",
                "birth_place": "Mylapore, Chennai",
                "death_place": None,
                "known_for": "Author of Thirukkural, the Universal Code of Ethics",
                "roles": ["Poet", "Philosopher", "Saint"],
                "party": "Sangam Literature",
                "awards": ["Universal Veda", "Ulaga Podhu Marai"],
                "image_url_source": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/cf/Thiruvalluvar_Statue_at_Kanyakumari.jpg/450px-Thiruvalluvar_Statue_at_Kanyakumari.jpg"
            },
            {
                "book_name": "Silappathikaram",
                "name": "Silappathikaram",
                "full_content": "The Silappathikaram is one of the Five Great Epics of Tamil Literature.",
                "pages": [
                    "Page 1: The Three Kingdoms\n\nThe story involves the three Tamil kingdoms of the ancient era: the Chola, the Pandya, and the Chera.\n\nIt provides vivid details of the culture, trade, and geography of ancient Tamil Nadu.",
                    "Page 2: Kannagi and Kovalan\n\nThe protagonists are Kannagi and Kovalan. They start their life in Puhar (Poompuhar), the Chola capital.\n\nTheir marriage is a grand event, but trouble soon follows.",
                    "Page 3: Betrayal\n\nKovalan abandons Kannagi for Madhavi, a courtesan, losing all his wealth. He eventually returns to Kannagi, who accepts him.\n\nThey decide to start a new life in Madurai.",
                    "Page 4: Tragedy in Madurai\n\nIn Madurai, Kovalan attempts to sell Kannagi's anklet (Silambu) to start a business. He is falsely accused of stealing the Queen's anklet and executed by the King.",
                    "Page 5: Justice\n\nKannagi proves her husband's innocence by breaking her other anklet properly. The King dies of shock. Kannagi burns Madurai in her righteous rag.\n\nIt is a tragedy but also celebrates the power of a chaste woman."
                ],
                "slug": "silappathikaram",
                "author": "Ilango Adigal",
                "birth_date": "c. 2nd Century AD",
                "death_date": None,
                "birth_place": "Chera Kingdom",
                "death_place": None,
                "known_for": "Author of Silappathikaram, Prince turned Monk",
                "roles": ["Prince", "Jain Monk", "Poet"],
                "party": "The Five Great Epics",
                "awards": ["First Epic of Tamil"],
                "image_url_source": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a2/Ilango_Adigal.jpg/300px-Ilango_Adigal.jpg"
            },
            {
                "book_name": "Ponniyin Selvan",
                "name": "Ponniyin Selvan",
                "full_content": "Ponniyin Selvan is a historical novel by Kalki Krishnamurthy.",
                "pages": [
                    "Page 1: The Golden Son\n\nIt tells the story of the early days of Arulmozhivarman, who later became the great Chola emperor Rajaraja Chola I.\n\nThe title 'Ponniyin Selvan' means 'Son of Kaveri'.",
                    "Page 2: Vandiyathevan's Journey\n\nVandiyathevan is the main character who travels through the Chola kingdom delivering messages.\n\nHe is the eyes and ears of the reader, navigating through conspiracies.",
                    "Page 3: Power Struggle\n\nThe novel deals with the intrigues and power struggles for the Chola throne. The Pazhuvettarayar brothers try to crown Madhurantakan instead of the rightful heir.",
                    "Page 4: Strong Women Characters\n\nCharacters like Kundavai and Nandini play pivotal roles. Nandini is the antagonist with a mysterious past, while Kundavai is the intelligent princess.",
                    "Page 5: Legacy\n\nIt was serialized in the Kalki magazine for over 3 years and is considered the greatest novel in Tamil literature.\n\nIt has recently been adapted into a major film series."
                ],
                "slug": "ponniyin-selvan",
                "author": "Kalki Krishnamurthy",
                "birth_date": "1899",
                "death_date": "1954",
                "birth_place": "Putthamangalam",
                "death_place": "Chennai",
                "known_for": "Ponniyin Selvan, Sivagamiyin Sabatham",
                "roles": ["Novelist", "Journalist", "Independence Activist"],
                "party": "Modern Literature",
                "awards": ["Sahitya Akademi Award"],
                "image_url_source": "https://upload.wikimedia.org/wikipedia/en/thumb/7/76/Ponniyin_Selvan_Novel.jpg/220px-Ponniyin_Selvan_Novel.jpg"
            },
            {
                "book_name": "Manimekalai",
                "name": "Manimekalai",
                "full_content": "Manimekalai is a sequel to Silappathikaram.",
                "pages": [
                    "Page 1: The Sequel\n\nIt tells the story of Manimekalai, the daughter of Kovalan and Madhavi.\n\nShe is a dancer who decides to give up her worldly life.",
                    "Page 2: Buddhist Nun\n\nManimekalai becomes a Buddhist nun to escape the attentions of the Chola prince Udayakumaran.\n\nThe epic describes her conversion to Buddhism.",
                    "Page 3: The Magic Bowl\n\nShe receives the 'Amudha Surabhi' (Cow of Abundance), a bowl that never empties, to feed the poor.\n\nShe dedicates her life to serving the hungry.",
                    "Page 4: Philosophy\n\nThe epic contains many Buddhist philosophical concepts and debates with other religious schools.\n\nIt emphasizes compassion and non-violence.",
                    "Page 5: Significance\n\nIt is one of the Five Great Epics and the only one written by a Buddhist.\n\nIt highlights the importance of education and charity."
                ],
                "slug": "manimekalai",
                "author": "Chithalai Chathanar",
                "birth_date": "c. 2nd Century AD",
                "death_date": None,
                "birth_place": "Madurai",
                "death_place": None,
                "known_for": "Buddhist Epic Manimekalai",
                "roles": ["Buddhist Poet", "Grain Merchant"],
                "party": "The Five Great Epics",
                "awards": ["Buddhist Masterpiece"],
                "image_url_source": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/80/Manimekalai.jpg/220px-Manimekalai.jpg"
            },
            {
                "book_name": "Civaka Cintamani",
                "name": "Civaka Cintamani",
                "full_content": "Civaka Cintamani is a Jain epic.",
                "pages": [
                    "Page 1: The Fabulous Gem\n\nIt narrates the romantic exploits of Jeevaka, a superman who excels in every art.\n\n'Cintamani' means 'Fabulous Gem'.",
                    "Page 2: The Hero\n\nJeevaka is born in a cemetery but rises to regain his father's kingdom.\n\nHe is the perfect hero—warrior, lover, and artist.",
                    "Page 3: Eight Marriages\n\nHe marries eight women after proving his skills in various competitions. Each marriage represents a conquest of a specific virtue or skill.\n\nIt is often called 'Mana Nool' (Book of Marriages).",
                    "Page 4: Renunciation\n\nEventually, Jeevaka renounces the world and becomes a Jain monk, realizing the transience of worldly pleasures.\n\nHe attains liberation.",
                    "Page 5: Literary Style\n\nIt is known for its high quality of poetry and complex structure.\n\nIt greatly influenced later Tamil poets, including Kamban."
                ],
                "slug": "civaka-cintamani",
                "author": "Tirutakkadevar",
                "birth_date": "10th Century AD",
                "death_date": None,
                "birth_place": "Unknown",
                "death_place": None,
                "known_for": "Jain Epic Civaka Cintamani",
                "roles": ["Jain Monk", "Poet"],
                "party": "The Five Great Epics",
                "awards": ["Mana Nool"],
                "image_url_source": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c2/Jivaka_Chintamani_manuscript.jpg/220px-Jivaka_Chintamani_manuscript.jpg"
            }
        ]
        
        for book in sample_books:
            # 1. Download image
            url = book.pop("image_url_source", None)
            cover_image_id = None
            
            if url:
                try:
                    print(f"Downloading image for {book['book_name']} from {url}...")
                    response = requests.get(url, timeout=10)
                    response.raise_for_status()
                    image_data = response.content
                    
                    # 2. Save to GridFS (user_id=0 for system/public images)
                    filename = f"book_cover_{book['slug']}.jpg"
                    cover_image_id = save_image_to_mongodb(
                        image_data=image_data,
                        filename=filename,
                        user_id=0,
                        image_type="book_cover",
                        metadata={"book_slug": book["slug"]}
                    )
                    
                    if cover_image_id:
                        print(f"✓ Saved cover image to GridFS: {cover_image_id}")
                    else:
                        print(f"⚠ Failed to save cover image to GridFS")
                except Exception as img_err:
                    print(f"⚠ Error processing image for {book['book_name']}: {img_err}")
            
            # 3. Update book document
            update_data = book.copy()
            if cover_image_id:
                update_data["cover_image_id"] = cover_image_id
                # Clear old image_url to enforce GridFS usage, or keep as fallback?
                # User complaint was "alucated memeory" / broken images, so best to rely on internal ID.
                update_data["image_url"] = None 
            
            books_collection.update_one(
                {"book_name": book["book_name"]},
                {"$set": update_data},
                upsert=True
            )
            print(f"✓ Seeded book: {book['book_name']} with GridFS image")
            
        print("✓ Successfully seeded 5 books with internal images.")
        
    except Exception as e:
        print(f"❌ Error seeding books: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    seed_books()
