"""
Document Ingestion Pipeline — Cybersecurity Awareness Agent
Loads markdown/text/PDF docs from data/docs/, chunks them,
and stores vectors in ChromaDB.
"""
import os
import sys
import yaml
from pathlib import Path
from typing import List
from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from tqdm import tqdm
from colorama import Fore, Style, init

sys.path.insert(0, str(Path(__file__).parent.parent))
from app.chunking_strategies import AdvancedChunkingStrategies

init(autoreset=True)
load_dotenv()


class DocumentIngestion:
    def __init__(self, config_path: str = "config.yaml", strategy: str = "recursive"):
        print(f"{Fore.CYAN}🔐 Cybersecurity RAG Agent — Document Ingestion{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   Chunking Strategy: {strategy.upper()}{Style.RESET_ALL}\n")

        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)

        # Support both data/docs and data/pdfs for backward compatibility
        self.docs_dir = Path("data/docs")
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        self.vectorstore_dir = Path(self.config["vectordb"]["persist_directory"])

        self.strategy_name = strategy
        self.text_splitter = self._get_chunking_strategy(strategy)

        print(f"{Fore.YELLOW}📥 Loading embedding model: {self.config['embeddings']['model_name']}{Style.RESET_ALL}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=self.config["embeddings"]["model_name"]
        )
        print(f"{Fore.GREEN}✅ Embedding model loaded{Style.RESET_ALL}\n")

    def _get_chunking_strategy(self, strategy: str):
        chunk_size    = self.config["chunking"]["chunk_size"]
        chunk_overlap = self.config["chunking"]["chunk_overlap"]

        strategies = {
            "token_based": AdvancedChunkingStrategies.token_based_with_overlap(
                chunk_size=512, chunk_overlap=128
            ),
            "semantic": AdvancedChunkingStrategies.semantic_chunking(
                chunk_size=chunk_size, chunk_overlap=chunk_overlap
            ),
            "agentic": AdvancedChunkingStrategies.agentic_chunking(
                max_chunk_size=1500, overlap=200
            ),
            "recursive": AdvancedChunkingStrategies.recursive_chunking(
                chunk_size=chunk_size, chunk_overlap=chunk_overlap
            ),
        }

        if strategy not in strategies:
            print(f"{Fore.YELLOW}⚠️  Unknown strategy '{strategy}', using 'recursive'{Style.RESET_ALL}")
            return strategies["recursive"]
        return strategies[strategy]

    def load_documents(self) -> List[Document]:
        """Load all .md, .txt, and .pdf files from data/docs/"""
        documents = []

        # Gather all supported files
        md_files  = list(self.docs_dir.glob("*.md"))
        txt_files = list(self.docs_dir.glob("*.txt"))
        pdf_files = list(self.docs_dir.glob("*.pdf"))
        all_files = md_files + txt_files + pdf_files

        if not all_files:
            print(f"{Fore.RED}❌ No documents found in {self.docs_dir}{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}💡 Add .md, .txt, or .pdf files to: {self.docs_dir.absolute()}{Style.RESET_ALL}")
            return documents

        print(f"{Fore.CYAN}📚 Found {len(all_files)} document(s){Style.RESET_ALL}\n")

        for file_path in tqdm(all_files, desc="Loading documents", colour="green"):
            try:
                if file_path.suffix == ".pdf":
                    docs = self._load_pdf(file_path)
                else:
                    docs = self._load_text(file_path)
                documents.extend(docs)
            except Exception as e:
                print(f"{Fore.RED}❌ Error loading {file_path.name}: {e}{Style.RESET_ALL}")

        print(f"\n{Fore.GREEN}✅ Loaded {len(documents)} page/section(s) from {len(all_files)} file(s){Style.RESET_ALL}\n")
        return documents

    def _load_text(self, file_path: Path) -> List[Document]:
        """Load a .md or .txt file as a single document."""
        text = file_path.read_text(encoding="utf-8")
        return [Document(
            page_content=text,
            metadata={"source": file_path.name, "page": 1, "type": file_path.suffix[1:]}
        )]

    def _load_pdf(self, file_path: Path) -> List[Document]:
        """Load a PDF page by page."""
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        docs = []
        for page_num, page in enumerate(reader.pages, start=1):
            text = page.extract_text()
            if text and text.strip():
                docs.append(Document(
                    page_content=text,
                    metadata={"source": file_path.name, "page": page_num,
                               "total_pages": len(reader.pages), "type": "pdf"}
                ))
        return docs

    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        print(f"{Fore.CYAN}✂️  Chunking with {self.strategy_name.upper()} strategy...{Style.RESET_ALL}")
        chunks = self.text_splitter.split_documents(documents)
        sizes  = [len(c.page_content) for c in chunks]
        print(f"{Fore.GREEN}✅ Created {len(chunks)} chunks{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   Avg: ~{sum(sizes)//len(sizes)} chars  |  Min: {min(sizes)}  |  Max: {max(sizes)}{Style.RESET_ALL}\n")
        return chunks

    def create_vectorstore(self, chunks: List[Document]):
        print(f"{Fore.CYAN}🗄️  Building vector database...{Style.RESET_ALL}")
        vectorstore = Chroma.from_documents(
            documents=chunks,
            embedding=self.embeddings,
            collection_name=self.config["vectordb"]["collection_name"],
            persist_directory=str(self.vectorstore_dir),
        )
        print(f"{Fore.GREEN}✅ Vector database ready{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   Location:   {self.vectorstore_dir.absolute()}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   Collection: {self.config['vectordb']['collection_name']}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   Vectors:    {len(chunks)}{Style.RESET_ALL}\n")
        return vectorstore

    def run(self):
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}🔐 CYBERSECURITY RAG AGENT — DOCUMENT INGESTION{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")

        documents = self.load_documents()
        if not documents:
            return

        chunks = self.chunk_documents(documents)
        self.create_vectorstore(chunks)

        print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.GREEN}🎉 INGESTION COMPLETE!{Style.RESET_ALL}")
        print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}\n")
        print(f"{Fore.CYAN}📊 Summary:{Style.RESET_ALL}")
        print(f"   Strategy : {self.strategy_name.upper()}")
        print(f"   Files    : {len(set(d.metadata['source'] for d in documents))}")
        print(f"   Sections : {len(documents)}")
        print(f"   Chunks   : {len(chunks)}")
        print(f"\n{Fore.YELLOW}🚀 Ready! Run: python main.py{Style.RESET_ALL}\n")


if __name__ == "__main__":
    strategy = sys.argv[1] if len(sys.argv) > 1 else "recursive"
    DocumentIngestion(strategy=strategy).run()
