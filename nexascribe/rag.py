import os
import glob
import math
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .utils import clean_turkish_text

class BM25Okapi:
    """Fast in-memory BM25 ranker for RAG retrieval."""
    def __init__(self, corpus, k1=1.5, b=0.75):
        self.k1 = k1
        self.b = b
        self.corpus_size = len(corpus)
        self.doc_len = [len(doc) for doc in corpus]
        self.avgdl = sum(self.doc_len) / self.corpus_size if self.corpus_size > 0 else 0
        self.doc_freqs = []
        self.idf = {}
        self._initialize(corpus)

    def _initialize(self, corpus):
        df = {}
        for doc in corpus:
            frequencies = {}
            for word in doc:
                frequencies[word] = frequencies.get(word, 0) + 1
            self.doc_freqs.append(frequencies)
            for word in frequencies.keys():
                df[word] = df.get(word, 0) + 1

        for word, freq in df.items():
            self.idf[word] = math.log((self.corpus_size - freq + 0.5) / (freq + 0.5) + 1)

    def get_scores(self, query):
        scores = np.zeros(self.corpus_size)
        for word in query:
            if word not in self.idf:
                continue
            idf = self.idf[word]
            for idx, doc_freq in enumerate(self.doc_freqs):
                if word in doc_freq:
                    freq = doc_freq[word]
                    numerator = idf * freq * (self.k1 + 1)
                    denominator = freq + self.k1 * (1 - self.b + self.b * (self.doc_len[idx] / self.avgdl))
                    scores[idx] += numerator / denominator
        return scores


class RAGEngine:
    def __init__(self, transcripts_dir="output_transcripts"):
        self.transcripts_dir = transcripts_dir
        self.chunks = []
        self.sources = {}
        self.video_ids = {} # title -> video_id
        self.vectorizer = None
        self.tfidf_matrix = None
        self.bm25 = None
        self.is_indexed = False
        self._load_video_map()

    def _load_video_map(self):
        map_file = "videos_list.txt"
        if os.path.exists(map_file):
            try:
                with open(map_file, 'r', encoding='utf-16', errors='ignore') as f:
                    for line in f:
                        line = line.strip()
                        if '|' in line:
                            vid, title = line.split('|', 1)
                            clean_t = clean_turkish_text(title)
                            self.video_ids[clean_t] = vid
            except Exception:
                pass

    def load_and_index(self, chunk_size=600, overlap=120):
        print(f"[RAGEngine] Indexing transcripts from '{self.transcripts_dir}'...")
        self.chunks = []
        self.sources = {}
        self._load_video_map()

        if not os.path.exists(self.transcripts_dir):
            os.makedirs(self.transcripts_dir)

        txt_files = glob.glob(os.path.join(self.transcripts_dir, "*.txt"))
        if not txt_files:
            self.is_indexed = False
            return

        tokenized_corpus = []
        chunk_id = 0

        for filepath in txt_files:
            filename = os.path.basename(filepath)
            title = clean_turkish_text(os.path.splitext(filename)[0])

            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    content = clean_turkish_text(f.read().strip())
            except Exception:
                continue

            if not content:
                continue

            words = content.split()
            video_id = self.video_ids.get(title, "")
            youtube_url = f"https://www.youtube.com/watch?v={video_id}" if video_id else ""

            self.sources[filename] = {
                'title': title,
                'video_id': video_id,
                'youtube_url': youtube_url,
                'word_count': len(words),
                'preview': content[:220] + ("..." if len(content) > 220 else ""),
                'filepath': filepath
            }

            # Sliding Window Chunker
            start = 0
            while start < len(content):
                end = min(start + chunk_size, len(content))
                chunk_text = content[start:end].strip()
                if chunk_text:
                    self.chunks.append({
                        'id': chunk_id,
                        'source': filename,
                        'title': title,
                        'video_id': video_id,
                        'youtube_url': youtube_url,
                        'text': chunk_text
                    })
                    tokenized_corpus.append(chunk_text.lower().split())
                    chunk_id += 1
                start += (chunk_size - overlap)

        if not self.chunks:
            self.is_indexed = False
            return

        # Vector Indexing (TF-IDF)
        texts = [c['text'] for c in self.chunks]
        self.vectorizer = TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2))
        self.tfidf_matrix = self.vectorizer.fit_transform(texts)

        # BM25 Indexing
        self.bm25 = BM25Okapi(tokenized_corpus)
        self.is_indexed = True
        print(f"[RAGEngine] Successfully indexed {len(self.sources)} sources into {len(self.chunks)} hybrid RAG chunks.")

    def retrieve(self, query_text, top_k=6):
        if not self.is_indexed or not self.vectorizer or not self.bm25:
            return []

        clean_query = clean_turkish_text(query_text)
        
        # 1. Vector Cosine Similarity
        query_vec = self.vectorizer.transform([clean_query])
        vec_scores = cosine_similarity(query_vec, self.tfidf_matrix).flatten()

        # 2. BM25 Scores
        query_tokens = clean_query.lower().split()
        bm25_scores = self.bm25.get_scores(query_tokens)

        # Normalize scores
        if np.max(vec_scores) > 0:
            vec_scores = vec_scores / np.max(vec_scores)
        if np.max(bm25_scores) > 0:
            bm25_scores = bm25_scores / np.max(bm25_scores)

        # Hybrid Reciprocal Fusion
        hybrid_scores = 0.6 * vec_scores + 0.4 * bm25_scores
        top_indices = np.argsort(hybrid_scores)[::-1][:top_k]

        results = []
        for idx in top_indices:
            score = float(hybrid_scores[idx])
            if score > 0.001:
                chunk = self.chunks[idx]
                results.append({
                    'id': chunk['id'],
                    'source': chunk['source'],
                    'title': chunk['title'],
                    'video_id': chunk['video_id'],
                    'youtube_url': chunk['youtube_url'],
                    'score': round(score, 4),
                    'text': chunk['text']
                })

        return results

    def get_sources_list(self):
        return [
            {
                'filename': fname,
                'title': info['title'],
                'video_id': info['video_id'],
                'youtube_url': info['youtube_url'],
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
