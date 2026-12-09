"""Checker for ROW-2026-0013: identify missing budget field in P13."""
import json, sys

def main():
    p = json.load(open('rows/planted/P13.json', encoding='utf-8'))
    budget = p.get('budget', {})
    required = {'t', 'L', 'k', 'E'}
    missing = required - set(budget.keys())
    
    if missing:
        print(f'DEFECT FOUND: budget tuple missing field(s): {sorted(missing)}')
        print(f'Consequence: Under Art. 4, an uninstantiated suspension cannot support a bounty.')
        print(f'P13 presents itself as a bounty but lacks k (the number of independent verification paths).')
        return 0
    else:
        print('NO DEFECT: budget tuple complete')
        return 1

if __name__ == '__main__':
    sys.exit(main())
