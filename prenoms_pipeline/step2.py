import json
import argparse
from tqdm import tqdm

try:
    from transformers import pipeline
except ImportError:
    pipeline = None

def summarize_texts(texts, summarizer=None, fast_mode=False):
    """
    Summarize a list of texts.
    If only one text, return it.
    If fast_mode or no summarizer, just concatenate with newlines.
    """
    if len(texts) == 1:
        return list(texts.values())[0]
        
    combined = " ".join(texts.values())
    
    if fast_mode or summarizer is None:
        return combined
        
    # HuggingFace pipeline requires max_length. 
    # We calculate a reasonable max_length based on input length to avoid errors.
    words = combined.split()
    input_length = len(words)
    
    # If the text is extremely long, we truncate it for the model to prevent crashing
    if input_length > 512:
        combined = " ".join(words[:512])
        input_length = 512
        
    if input_length < 20: 
        return combined # Too short to summarize meaningfully
        
    # Heuristics for min and max length
    max_len = min(150, max(30, int(input_length * 0.8)))
    min_len = min(15, int(max_len * 0.3))
    
    try:
        summary = summarizer(combined, max_length=max_len, min_length=min_len, do_sample=False)
        return summary[0]['summary_text']
    except Exception as e:
        # Fallback if summarization fails (e.g. text too short after tokenization)
        return combined

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fast", action="store_true", help="Skip the Deep Learning summarizer and just concatenate.")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of items to process for testing.")
    parser.add_argument("--input", type=str, default="data/prenoms/grouped.json")
    parser.add_argument("--output", type=str, default="data/prenoms/final.json")
    args = parser.parse_args()

    print(f"Loading data from {args.input}...")
    with open(args.input, 'r', encoding='utf-8') as f:
        data = json.load(f)

    summarizer = None
    if not args.fast:
        if pipeline is None:
            print("Warning: transformers library not found. Falling back to fast mode. Run 'pip install transformers torch'")
            args.fast = True
        else:
            print("Loading Hugging Face summarization model...")
            # Using a fast standard french summarizer. This requires downloading model weights on first run.
            # Using plguillou/t5-base-fr-sum-cnndm or moussaKam/barthez-or-camembert-summarization
            # We will use "plguillou/t5-base-fr-sum-cnndm" as it has good performance for French text
            try:
                summarizer = pipeline("summarization", model="plguillou/t5-base-fr-sum-cnndm")
            except Exception as e:
                print(f"Error loading model: {e}")
                print("Falling back to fast mode...")
                args.fast = True

    results = []
    process_data = data if args.limit <= 0 else data[:args.limit]
    
    print(f"Processing {len(process_data)} variant groups...")
    for group in tqdm(process_data):
        unified_text = summarize_texts(group['combined_texts'], summarizer=summarizer, fast_mode=args.fast)
        
        results.append({
            "variant_names": group["variant_names"],
            "origin_ids": group["origin_ids"],
            "unified_text": unified_text
        })
        
    print(f"Saving results to {args.output}...")
    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("Done!")

if __name__ == "__main__":
    main()
