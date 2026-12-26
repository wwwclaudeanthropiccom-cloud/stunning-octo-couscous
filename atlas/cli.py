"""Command-line inspection of the Atlas experiment registry."""
import argparse
import json
from .retention import list_experiments

def main():
    parser=argparse.ArgumentParser(description="Inspect trained LLM LAB / Atlas experiments")
    parser.add_argument("--json",action="store_true",help="Print machine-readable JSON")
    args=parser.parse_args()
    rows=list_experiments()
    if args.json:
        print(json.dumps(rows,indent=2))
        return
    if not rows:
        print("Atlas registry is empty. Run the Build datasets, train models, and update Atlas workflow.")
        return
    for row in rows:
        print(f"{row['dataset']} | {row['task']} | rows={row['rows']} | features={row['features']} | metrics={row['metrics']} | model={row['model_path']}")

if __name__=="__main__":
    main()
