from fastapi import FastAPI, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from uuid import uuid4
from datetime import datetime

# Internal imports from your other files
from app.mongodb import user_collection, book_collection
from app.models import UserCreate, UserDB, BookBase, BookDB
from app.auth_utils import (
    hash_password, 
    verify_password, 
    create_access_token, 
    SECRET_KEY, 
    ALGORITHM
)

app = FastAPI()

# This tells FastAPI how to find the token in the 'Authorize' header
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# --- AUTHENTICATION DEPENDENCY ---
async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return {"id": user_id}
    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")

# --- AUTH ROUTES ---

@app.post("/auth/signup")
async def signup(user_data: UserCreate):
    existing_user = await user_collection.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    new_user = UserDB(
        id=uuid4(),
        email=user_data.email,
        hashed_password=hash_password(user_data.password)
    )
    user_dict = new_user.model_dump()
    user_dict["id"] = str(user_dict["id"]) 
    await user_collection.insert_one(user_dict)
    return {"message": "User created successfully"}

@app.post("/auth/login")
async def login(user_data: UserCreate):
    user = await user_collection.find_one({"email": user_data.email})
    if not user or not verify_password(user_data.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_access_token(data={"sub": str(user["id"])})
    return {"access_token": token, "token_type": "bearer"}

@app.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    user = await user_collection.find_one({"id": current_user["id"]})
    if user:
        user.pop("hashed_password", None) # Don't return the password!
        return user
    raise HTTPException(status_code=404, detail="User not found")

# --- BOOK CRUD ROUTES ---

@app.post("/books/")
async def create_book(book: BookBase, current_user: dict = Depends(get_current_user)):
    new_book = BookDB(
        **book.model_dump(), 
        user_id=current_user["id"]
    )
    book_dict = new_book.model_dump()
    book_dict["id"] = str(book_dict["id"])
    await book_collection.insert_one(book_dict)
    return book_dict

@app.get("/books/")
async def list_books(genre: str = None):
    query = {}
    if genre:
        query["genre"] = genre
    # Get books from DB and clean up for JSON response
    cursor = book_collection.find(query)
    books = await cursor.to_list(length=100)
    for b in books:
        b.pop("_id", None) # Remove MongoDB's internal ID
    return books

@app.get("/books/{id}")
async def get_book(id: str):
    book = await book_collection.find_one({"id": id})
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    book.pop("_id", None)
    return book

@app.delete("/books/{id}")
async def delete_book(id: str, current_user: dict = Depends(get_current_user)):
    book = await book_collection.find_one({"id": id})
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Ownership Check
    if book["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to delete this book")
    
    await book_collection.delete_one({"id": id})
    return {"message": "Book deleted successfully"}