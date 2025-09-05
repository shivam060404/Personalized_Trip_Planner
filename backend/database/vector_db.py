import os
import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
import numpy as np
from datetime import datetime

logger = logging.getLogger(__name__)

@dataclass
class VectorSearchResult:
    """Result from vector similarity search"""
    id: str
    content: str
    metadata: Dict[str, Any]
    distance: float
    score: float  # 1 - distance for similarity score

@dataclass
class EmbeddingDocument:
    """Document for embedding storage"""
    id: str
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = None

class ChromaVectorDB:
    """Chroma vector database for embeddings and similarity search"""
    
    def __init__(self):
        self.client = None
        self.embedding_function = None
        self.collections = {}
        
        # Configuration
        self.persist_directory = os.getenv(
            "CHROMA_PERSIST_DIR", 
            "./data/chroma_db"
        )
        self.embedding_model = os.getenv(
            "EMBEDDING_MODEL", 
            "sentence-transformers/all-MiniLM-L6-v2"
        )
        
        # Collection names
        self.COLLECTIONS = {
            "user_preferences": "user_preferences",
            "destinations": "destinations", 
            "activities": "activities",
            "itineraries": "itineraries",
            "feedback": "user_feedback",
            "knowledge": "travel_knowledge"
        }
    
    async def initialize(self):
        """Initialize Chroma client and collections"""
        try:
            # Create persist directory if it doesn't exist
            os.makedirs(self.persist_directory, exist_ok=True)
            
            # Initialize Chroma client
            self.client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Initialize embedding function
            if "openai" in self.embedding_model.lower():
                openai_api_key = os.getenv("OPENAI_API_KEY")
                if openai_api_key:
                    self.embedding_function = embedding_functions.OpenAIEmbeddingFunction(
                        api_key=openai_api_key,
                        model_name="text-embedding-ada-002"
                    )
                else:
                    logger.warning("OpenAI API key not found, using default embedding function")
                    self.embedding_function = embedding_functions.DefaultEmbeddingFunction()
            else:
                # Use sentence transformers
                self.embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
                    model_name=self.embedding_model
                )
            
            # Create collections
            await self._create_collections()
            
            logger.info(f"Chroma vector database initialized with {len(self.collections)} collections")
            
        except Exception as e:
            logger.error(f"Failed to initialize Chroma vector database: {e}")
            raise
    
    async def _create_collections(self):
        """Create all required collections"""
        for collection_key, collection_name in self.COLLECTIONS.items():
            try:
                collection = self.client.get_or_create_collection(
                    name=collection_name,
                    embedding_function=self.embedding_function,
                    metadata={"description": f"Collection for {collection_key}"}
                )
                self.collections[collection_key] = collection
                logger.debug(f"Created/retrieved collection: {collection_name}")
            except Exception as e:
                logger.error(f"Failed to create collection {collection_name}: {e}")
                raise
    
    async def add_documents(
        self, 
        collection_key: str, 
        documents: List[EmbeddingDocument]
    ) -> bool:
        """Add documents to a collection"""
        try:
            if collection_key not in self.collections:
                raise ValueError(f"Collection {collection_key} not found")
            
            collection = self.collections[collection_key]
            
            # Prepare data for insertion
            ids = [doc.id for doc in documents]
            contents = [doc.content for doc in documents]
            metadatas = [doc.metadata for doc in documents]
            
            # Add embeddings if provided, otherwise let Chroma generate them
            if documents[0].embedding is not None:
                embeddings = [doc.embedding for doc in documents]
                collection.add(
                    ids=ids,
                    documents=contents,
                    metadatas=metadatas,
                    embeddings=embeddings
                )
            else:
                collection.add(
                    ids=ids,
                    documents=contents,
                    metadatas=metadatas
                )
            
            logger.debug(f"Added {len(documents)} documents to {collection_key}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add documents to {collection_key}: {e}")
            return False
    
    async def search_similar(
        self,
        collection_key: str,
        query: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        include_distances: bool = True
    ) -> List[VectorSearchResult]:
        """Search for similar documents"""
        try:
            if collection_key not in self.collections:
                raise ValueError(f"Collection {collection_key} not found")
            
            collection = self.collections[collection_key]
            
            # Perform similarity search
            results = collection.query(
                query_texts=[query],
                n_results=n_results,
                where=where,
                include=["documents", "metadatas", "distances"]
            )
            
            # Format results
            search_results = []
            if results["ids"] and results["ids"][0]:
                for i in range(len(results["ids"][0])):
                    distance = results["distances"][0][i] if results["distances"] else 0.0
                    score = 1.0 - distance  # Convert distance to similarity score
                    
                    search_results.append(VectorSearchResult(
                        id=results["ids"][0][i],
                        content=results["documents"][0][i],
                        metadata=results["metadatas"][0][i] or {},
                        distance=distance,
                        score=score
                    ))
            
            logger.debug(f"Found {len(search_results)} similar documents in {collection_key}")
            return search_results
            
        except Exception as e:
            logger.error(f"Failed to search in {collection_key}: {e}")
            return []
    
    async def search_by_embedding(
        self,
        collection_key: str,
        embedding: List[float],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None
    ) -> List[VectorSearchResult]:
        """Search using pre-computed embedding"""
        try:
            if collection_key not in self.collections:
                raise ValueError(f"Collection {collection_key} not found")
            
            collection = self.collections[collection_key]
            
            # Perform similarity search with embedding
            results = collection.query(
                query_embeddings=[embedding],
                n_results=n_results,
                where=where,
                include=["documents", "metadatas", "distances"]
            )
            
            # Format results
            search_results = []
            if results["ids"] and results["ids"][0]:
                for i in range(len(results["ids"][0])):
                    distance = results["distances"][0][i] if results["distances"] else 0.0
                    score = 1.0 - distance
                    
                    search_results.append(VectorSearchResult(
                        id=results["ids"][0][i],
                        content=results["documents"][0][i],
                        metadata=results["metadatas"][0][i] or {},
                        distance=distance,
                        score=score
                    ))
            
            return search_results
            
        except Exception as e:
            logger.error(f"Failed to search by embedding in {collection_key}: {e}")
            return []
    
    async def update_document(
        self,
        collection_key: str,
        document_id: str,
        content: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        embedding: Optional[List[float]] = None
    ) -> bool:
        """Update an existing document"""
        try:
            if collection_key not in self.collections:
                raise ValueError(f"Collection {collection_key} not found")
            
            collection = self.collections[collection_key]
            
            # Prepare update data
            update_data = {"ids": [document_id]}
            
            if content is not None:
                update_data["documents"] = [content]
            
            if metadata is not None:
                update_data["metadatas"] = [metadata]
            
            if embedding is not None:
                update_data["embeddings"] = [embedding]
            
            collection.update(**update_data)
            
            logger.debug(f"Updated document {document_id} in {collection_key}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update document {document_id} in {collection_key}: {e}")
            return False
    
    async def delete_document(self, collection_key: str, document_id: str) -> bool:
        """Delete a document from collection"""
        try:
            if collection_key not in self.collections:
                raise ValueError(f"Collection {collection_key} not found")
            
            collection = self.collections[collection_key]
            collection.delete(ids=[document_id])
            
            logger.debug(f"Deleted document {document_id} from {collection_key}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete document {document_id} from {collection_key}: {e}")
            return False
    
    async def get_collection_stats(self, collection_key: str) -> Dict[str, Any]:
        """Get statistics for a collection"""
        try:
            if collection_key not in self.collections:
                raise ValueError(f"Collection {collection_key} not found")
            
            collection = self.collections[collection_key]
            count = collection.count()
            
            return {
                "name": collection.name,
                "count": count,
                "metadata": collection.metadata
            }
            
        except Exception as e:
            logger.error(f"Failed to get stats for {collection_key}: {e}")
            return {}
    
    async def reset_collection(self, collection_key: str) -> bool:
        """Reset (clear) a collection"""
        try:
            if collection_key not in self.collections:
                raise ValueError(f"Collection {collection_key} not found")
            
            collection_name = self.COLLECTIONS[collection_key]
            
            # Delete and recreate collection
            self.client.delete_collection(name=collection_name)
            
            collection = self.client.create_collection(
                name=collection_name,
                embedding_function=self.embedding_function,
                metadata={"description": f"Collection for {collection_key}"}
            )
            
            self.collections[collection_key] = collection
            
            logger.info(f"Reset collection {collection_key}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to reset collection {collection_key}: {e}")
            return False
    
    async def health_check(self) -> Dict[str, Any]:
        """Check the health of the vector database"""
        try:
            if not self.client:
                return {"status": "error", "message": "Client not initialized"}
            
            # Test basic functionality
            test_collection = "health_check_test"
            
            # Create temporary collection
            collection = self.client.get_or_create_collection(
                name=test_collection,
                embedding_function=self.embedding_function
            )
            
            # Add test document
            test_doc = EmbeddingDocument(
                id="test_doc",
                content="This is a test document for health check",
                metadata={"test": True, "timestamp": datetime.now().isoformat()}
            )
            
            collection.add(
                ids=[test_doc.id],
                documents=[test_doc.content],
                metadatas=[test_doc.metadata]
            )
            
            # Test search
            results = collection.query(
                query_texts=["test document"],
                n_results=1
            )
            
            # Clean up
            self.client.delete_collection(name=test_collection)
            
            # Get collection stats
            stats = {}
            for key in self.collections:
                stats[key] = await self.get_collection_stats(key)
            
            return {
                "status": "healthy",
                "embedding_model": self.embedding_model,
                "persist_directory": self.persist_directory,
                "collections": stats,
                "test_result": "passed" if results["ids"] else "failed"
            }
            
        except Exception as e:
            logger.error(f"Vector database health check failed: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    async def close(self):
        """Close the vector database connection"""
        try:
            # Chroma doesn't require explicit closing, but we can clear references
            self.collections.clear()
            self.client = None
            self.embedding_function = None
            
            logger.info("Vector database connection closed")
            
        except Exception as e:
            logger.error(f"Error closing vector database: {e}")

# Global vector database instance
vector_db = ChromaVectorDB()

# Convenience functions
async def initialize_vector_db():
    """Initialize the vector database"""
    await vector_db.initialize()

async def get_vector_db() -> ChromaVectorDB:
    """Get the vector database instance"""
    if vector_db.client is None:
        await vector_db.initialize()
    return vector_db

async def close_vector_db():
    """Close the vector database"""
    await vector_db.close()

async def vector_db_health_check() -> Dict[str, Any]:
    """Check vector database health"""
    return await vector_db.health_check()