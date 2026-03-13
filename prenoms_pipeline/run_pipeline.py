
import argparse
import os
import sys
try:
    import config
    os.environ["HF_TOKEN"] = config.HF_TOKEN
except ImportError:
    pass

def check_file(filepath):
    if not os.path.exists(filepath):
        print(f"Error: {filepath} not found.")
        sys.exit(1)

def run_step1():
    print("--- Running Step 1: Grouping Variants (Prénoms) ---")
    names_p = 'data/prenoms/raw.json'
    origins_p = 'data/prenoms/origins.json'
    output_p = 'data/prenoms/grouped.json'
    check_file(names_p)
    check_file(origins_p)
    
    args = ["step1.py", "--names", names_p, "--origins", origins_p, "--output", output_p]
    old_sys_argv = sys.argv
    sys.argv = args
    try:
        import step1
        step1.main()
    except Exception as e:
        print(f"Error in step 1: {e}")
    finally:
        sys.argv = old_sys_argv

def run_step2(fast=False, limit=0):
    print("--- Running Step 2: Summarization (Prénoms) ---")
    input_p = 'data/prenoms/grouped.json'
    output_p = 'data/prenoms/final.json'
    check_file(input_p)
    
    args = ["step2.py", "--input", input_p, "--output", output_p]
    if fast: args.append("--fast")
    if limit > 0: args.extend(["--limit", str(limit)])
        
    old_sys_argv = sys.argv
    sys.argv = args
    try:
        import step2
        step2.main()
    except Exception as e:
        print(f"Error in step 2: {e}")
    finally:
        sys.argv = old_sys_argv

def run_step3(limit=500):
    print(f"--- Running Step 3: Scraping prenoms.com (objectif: {limit} prénoms) ---")
    try:
        import step3
        step3.build_offline_db(limit=limit, csv_path='prenoms-2024-dpt.csv')
    except Exception as e:
        print(f"Error in step 3: {e}")

def main():
    parser = argparse.ArgumentParser(description="Pipeline Prénoms")
    parser.add_argument("--step", type=str, choices=["1", "2", "3", "all"], default="all", help="Step to run")
    parser.add_argument("--fast", action="store_true", help="Fast mode for step 2")
    parser.add_argument("--limit", type=int, default=0, help="Limit for step 2 or 3")
    args = parser.parse_args()
    
    # Add the local directory to sys.path to ensure imports work
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    
    if args.step in ["1", "all"]: run_step1()
    if args.step in ["2", "all"]: run_step2(fast=args.fast, limit=args.limit)
    if args.step == "3": run_step3(limit=args.limit)

if __name__ == "__main__":
    main()
