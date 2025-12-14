try:
    from mongodb import get_all_books
    books = get_all_books() or []
    print(f"Total books found: {len(books)}")
    for b in books:
        name = b.get('book_name') or b.get('name')
        pages = b.get('pages')
        page_count = len(pages) if isinstance(pages, list) else 0
        image_url = b.get('image_url')
        birth_date = b.get('birth_date')
        image_status = "Internal (GridFS)" if image_url and image_url.startswith("/api/images/") else f"External ({image_url})" if image_url else "Missing"
        print(f"Book: {name}, Pages: {page_count}, Image: {image_status}, Born: {birth_date}")
except Exception as e:
    print(f"Error: {e}")
