import os
import glob
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

class RAGEngine:
    def __init__(self, transcripts_dir="output_transcripts"):
        self.transcripts_dir = transcripts_dir
        self.chunks = []      # list of dicts: {'source': str, 'text': str, 'id': int}
        self.sources = {}     # dict: {filename: {'title': str, 'word_count': int, 'content': str}}
        self.vectorizer = None
        self.tfidf_matrix = None
        self.is_indexed = False

    def load_and_index(self, chunk_size=600, overlap=100):
        print(f"[RAGEngine] Indexing transcripts from '{self.transcripts_dir}'...")
        self.chunks = []
        self.sources = {}

        if not os.path.exists(self.transcripts_dir):
            os.makedirs(self.transcripts_dir)

        txt_files = glob.glob(os.path.join(self.transcripts_dir, "*.txt"))
        if not txt_files:
            print("[RAGEngine] No transcript files found to index.")
            self.is_indexed = False
            return

        chunk_id = 0
        for filepath in txt_files:
            filename = os.path.basename(filepath)
            title = os.path.splitext(filename)[0]

            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read().strip()
            except Exception as e:
                print(f"[RAGEngine] Could not read {filename}: {e}")
                continue

            words = content.split()
            word_count = len(words)
            self.sources[filename] = {
                'title': title,
                'word_count': word_count,
                'preview': content[:200] + ("..." if len(content) > 200 else ""),
                'filepath': filepath
            }

            # Simple sliding window chunker
            if not content:
                continue

            start = 0
            while start < len(content):
                end = min(start + chunk_size, len(content))
                chunk_text = content[start:end].strip()
                if chunk_text:
                    self.chunks.append({
                        'id': chunk_id,
                        'source': filename,
                        'title': title,
                        'text': chunk_text
                    })
                    chunk_id += 1
                start += (chunk_size - overlap)

        if not self.chunks:
            print("[RAGEngine] No valid chunks generated.")
            self.is_indexed = False
            return

        # Build TF-IDF Semantic Index
        texts = [c['text'] for c in self.chunks]
        self.vectorizer = TfidfVectorizer(
            sublinear_tf=True,
            ngram_range=(1, 2),
            stop_words=None  # Keep multilingual support (Turkish/English)
        )
        self.tfidf_matrix = self.vectorizer.fit_transform(texts)
        self.is_indexed = True
        print(f"[RAGEngine] Indexed {len(self.sources)} sources into {len(self.chunks)} semantic chunks.")

    def retrieve(self, query_text, top_k=5):
        if not self.is_indexed or not self.vectorizer:
            return []

        query_vec = self.vectorizer.transform([query_text])
        similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()

        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = []
        for idx in top_indices:
            score = float(similarities[idx])
            if score > 0.01:  # threshold
                chunk = self.chunks[idx]
                results.append({
                    'id': chunk['id'],
                    'source': chunk['source'],
                    'title': chunk['title'],
                    'score': round(score, 4),
                    'text': chunk['text']
                })

        return results

    def get_sources_list(self):
        return [
            {
                'filename': fname,
                'title': info['title'],
                'word_count': info['word_count'],
                'preview': info['preview']
            }
            for fname, info in self.sources.items()
        ]

    def get_stats(self):
        total_words = sum(s['word_count'] for s in self.sources.values())
        return {
            'total_sources': len(self.sources),
            'total_chunks': len(self.chunks),
            'total_words': total_words,
            'is_indexed': self.is_indexed
        }
