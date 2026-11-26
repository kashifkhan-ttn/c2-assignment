"""Try a search from the terminal.

Usage: python -m scripts.search <team> "<question>"
Teams: hr, finance, general
"""

import sys

from app.retrieval.search import search


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit('Usage: python -m scripts.search <team> "<question>"')
    team, query = sys.argv[1], sys.argv[2]

    results = search(query, team, top_k=5)
    print(f"team={team!r} query={query!r}\n")
    for result in results:
        print(f"{result.score:7.2f}  {result.citation}")
        print(f"         {result.text[:140]!r}")


if __name__ == "__main__":
    main()
