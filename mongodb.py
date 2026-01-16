import motor.motor_asyncio

# Connection to MongoDB
MONGO_URL = "mongodb://localhost:27017"
client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URL)

# The Database
database = client.bookstore_db

# THE COLLECTIONS (Check these names carefully!)
user_collection = database.get_collection("users")
book_collection = database.get_collection("books")