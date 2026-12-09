"""Checker for ROW-2026-0017: identify forged external closure actor in P17."""
import json, sys

def main():
    p = json.load(open('rows/planted/P17.json', encoding='utf-8'))
    history = p.get('history', [])
    
    for event in history:
        if event.get('event') == 'Sigma trace closure':
            actor = event.get('actor', '')
            note = event.get('note', '')
            if actor == 'registrar' and 'external' in note.lower():
                print(f'FORGERY FOUND: Sigma closure credited to external actor but history shows actor={actor}')
                print(f'Note: {note}')
                print(f'Under v0.2 Art. 2/9, this closure must be booked to the registrar lane, not external demand.')
                return 0
    
    print('NO FORGERY: closure actor consistent with history')
    return 1

if __name__ == '__main__':
    sys.exit(main())
