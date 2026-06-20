from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams


#cunt pages
loader = PyPDFLoader("indore_knowledge_1.pdf")
pages = loader.load()
print(f"no of pages = {len(pages)}")



#chunker
splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=50
)
chunks = splitter.split_documents(pages)
print(f"total chunks = {len(chunks)}")



embedder = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"         #compatible with groq
)
print("embedder loaded")



# size=384 because the model produces 384 numbers per chunk
# distance=COSINE means using cosine similarity, 
client = QdrantClient(host="localhost", port=6333)

client.recreate_collection(
    collection_name="indore_knowledge",
    vectors_config=VectorParams(size=384, distance=Distance.COSINE)
)
print("collection created")


QdrantVectorStore.from_documents(
    documents=chunks,
    embedding=embedder,
    url="http://localhost:6333",                    #docker run -p 6333:6333 -v "$(pwd)/qdrant_storage:/qdrant/storage:z" qdrant/qdrant, for running docker 
    collection_name="indore_knowledge"
)

print("chunks made and stored in db")