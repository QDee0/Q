import os
import json
import numpy as np

KNOWLEDGE_DIR = "knowledge_base"
INDEX_FILE = "knowledge_index.json"

class RAGManager:
    def __init__(self):
        self.chunks = []
        self.word_vectorizer = None
        self.char_vectorizer = None
        self.word_tfidf_matrix = None
        self.char_tfidf_matrix = None
        self.is_indexed = False
        
        if not os.path.exists(KNOWLEDGE_DIR):
            os.makedirs(KNOWLEDGE_DIR)
            
    def get_files(self):
        if not os.path.exists(KNOWLEDGE_DIR):
            return []
        return [f for f in os.listdir(KNOWLEDGE_DIR) if f.endswith(('.txt', '.pdf', '.docx', '.md'))]
        
    def _run_git_commit(self, message):
        """Runs git init, add, and commit on knowledge base directory. Fails silently if git is not on path."""
        try:
            import subprocess
            git_dir = os.path.join(KNOWLEDGE_DIR, ".git")
            if not os.path.exists(git_dir):
                subprocess.run(["git", "init"], cwd=KNOWLEDGE_DIR, capture_output=True, text=True)
            
            subprocess.run(["git", "add", "."], cwd=KNOWLEDGE_DIR, capture_output=True, text=True)
            subprocess.run(["git", "commit", "-m", message], cwd=KNOWLEDGE_DIR, capture_output=True, text=True)
        except Exception as e:
            print(f"[Git RAG] Автокоміт пропущено (Git відсутній): {e}")

    def add_file(self, filepath):
        import shutil
        if not os.path.exists(filepath):
            return False
            
        filename = os.path.basename(filepath)
        dest_path = os.path.join(KNOWLEDGE_DIR, filename)
        try:
            shutil.copy2(filepath, dest_path)
            self.rebuild_index()
            self._run_git_commit(f"Auto commit: added {filename}")
            return True
        except Exception as e:
            print(f"Помилка додавання файлу: {e}")
            return False
            
    def remove_file(self, filename):
        path = os.path.join(KNOWLEDGE_DIR, filename)
        if os.path.exists(path):
            try:
                os.remove(path)
                self.rebuild_index()
                self._run_git_commit(f"Auto commit: removed {filename}")
                return True
            except Exception as e:
                print(f"Помилка видалення файлу: {e}")
                return False
        return False

    def extract_text(self, filepath):
        text = ""
        ext = os.path.splitext(filepath)[1].lower()
        
        try:
            if ext in [".txt", ".md"]:
                with open(filepath, "r", encoding="utf-8") as f:
                    text = f.read()
            elif ext == ".docx":
                import docx
                doc = docx.Document(filepath)
                text = "\n".join([para.text for para in doc.paragraphs])
            elif ext == ".pdf":
                import fitz  # PyMuPDF
                doc = fitz.open(filepath)
                for page in doc:
                    text += page.get_text() + "\n"
        except Exception as e:
            print(f"Помилка читання {filepath}: {e}")
            
        return text

    def chunk_text(self, text, filename, chunk_size=300):
        words = text.split()
        chunks = []
        for i in range(0, len(words), chunk_size):
            chunk_words = words[i:i + chunk_size]
            chunk_text = " ".join(chunk_words)
            if len(chunk_text.strip()) > 20:
                chunks.append({"text": chunk_text, "source": filename})
        return chunks

    def rebuild_index(self):
        self.chunks = []
        files = self.get_files()
        
        if not files:
            self.word_tfidf_matrix = None
            self.char_tfidf_matrix = None
            self.is_indexed = False
            return
            
        for f in files:
            path = os.path.join(KNOWLEDGE_DIR, f)
            text = self.extract_text(path)
            file_chunks = self.chunk_text(text, f)
            self.chunks.extend(file_chunks)
            
        if not self.chunks:
            self.word_tfidf_matrix = None
            self.char_tfidf_matrix = None
            self.is_indexed = False
            return
            
        from sklearn.feature_extraction.text import TfidfVectorizer
        if self.word_vectorizer is None:
            self.word_vectorizer = TfidfVectorizer(stop_words=None, token_pattern=r"(?u)\b\w+\b")
        if self.char_vectorizer is None:
            self.char_vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5))
            
        corpus = [c["text"] for c in self.chunks]
        self.word_tfidf_matrix = self.word_vectorizer.fit_transform(corpus)
        self.char_tfidf_matrix = self.char_vectorizer.fit_transform(corpus)
        self.is_indexed = True
        print(f"[RAG] Проіндексовано {len(files)} файлів, {len(self.chunks)} фрагментів.")

    def search(self, query, top_k=3):
        if not self.is_indexed or not self.chunks:
            self.rebuild_index()
            
        if not self.is_indexed:
            return []
            
        from sklearn.metrics.pairwise import cosine_similarity
            
        # 1. Спробуємо знайти за точним збігом слів
        query_vec = self.word_vectorizer.transform([query])
        similarities = cosine_similarity(query_vec, self.word_tfidf_matrix).flatten()
        top_indices = similarities.argsort()[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            score = similarities[idx]
            if score > 0.1: # Достатньо впевнений збіг
                results.append({
                    "text": self.chunks[idx]["text"],
                    "source": self.chunks[idx]["source"],
                    "score": score
                })
                
        # 2. Якщо точних збігів мало, застосуємо субсимвольний аналізатор як фолбек (семантичний збіг)
        if len(results) < top_k and self.char_tfidf_matrix is not None:
            query_char_vec = self.char_vectorizer.transform([query])
            char_similarities = cosine_similarity(query_char_vec, self.char_tfidf_matrix).flatten()
            char_top_indices = char_similarities.argsort()[-top_k:][::-1]
            
            existing_texts = {r["text"] for r in results}
            for idx in char_top_indices:
                score = char_similarities[idx]
                text = self.chunks[idx]["text"]
                if score > 0.05 and text not in existing_texts:
                    results.append({
                        "text": text,
                        "source": self.chunks[idx]["source"],
                        "score": score
                    })
                    existing_texts.add(text)
                    if len(results) >= top_k:
                        break
                        
        return results[:top_k]

# Синглтон для доступу звідусіль
# Синглтон для доступу звідусіль
rag_instance = RAGManager()

# Фоновий потік для відбудови індексу при старті, щоб уникнути фрізів GUI
import threading
threading.Thread(target=rag_instance.rebuild_index, daemon=True).start()

def search_knowledge_base(query, top_k=3):
    return rag_instance.search(query, top_k)
