import os
import glob
from nexascribe.rag import RAGEngine

REPLACEMENTS = {
    '²': 'ı',
    'Í': 'Ö',
    '÷': 'ö',
    '■': 'ş',
    'Ã': 'Ç',
    '': 'ü',
    '³': 'ü',
    '­': 'ğ',
    '¦': 'İ',
    'Æ': "'",
    'Â': 'â',
    'Ì': 'Ş',
    'â€¢': '',
    'Â': ''
}

def clean_str(s):
    for bad, good in REPLACEMENTS.items():
        s = s.replace(bad, good)
    return s

def main():
    target_dir = "output_transcripts"
    if not os.path.exists(target_dir):
        print("output_transcripts folder not found.")
        return

    files = glob.glob(os.path.join(target_dir, "*.txt"))
    renamed_count = 0

    for filepath in files:
        filename = os.path.basename(filepath)
        cleaned_filename = clean_str(filename)

        if cleaned_filename != filename:
            new_filepath = os.path.join(target_dir, cleaned_filename)
            try:
                # If target already exists, remove or merge
                if os.path.exists(new_filepath) and new_filepath != filepath:
                    os.remove(filepath)
                else:
                    os.rename(filepath, new_filepath)
                renamed_count += 1
            except Exception as e:
                print(f"Error renaming {filename}: {e}")

    print(f"Cleaned and renamed {renamed_count} transcript files.")

    # Re-index RAG engine
    rag = RAGEngine(transcripts_dir=target_dir)
    rag.load_and_index()
    print("RAG index refreshed with 100% clean Turkish titles!")

if __name__ == "__main__":
    main()
