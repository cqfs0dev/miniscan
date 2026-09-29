# miniscan/cli.py
# Point d'entree en ligne de commande. Orchestration complete : voir module 15.
# NB : ceci est un SQUELETTE. La logique reste a implementer.
import argparse

def run_scan(args):
    # TODO (module 15) : orchestrer le pipeline
    #   recon passif -> expansion des cibles -> decouverte d'hotes -> scan de ports
    #   -> detection de services -> fingerprinting/enumeration web -> detection par signatures
    #   -> assemblage du rapport (JSON + resume) -> notification eventuelle.
    raise NotImplementedError("Orchestration a implementer - voir module 15")

def main():
    parser = argparse.ArgumentParser(
        prog="miniscan",
        description="Scanner de reconnaissance educatif - usage autorise uniquement (voir DISCLAIMER.md)",
    )
    sub = parser.add_subparsers(dest="commande")
    s = sub.add_parser("scan", help="lance un scan orchestre")
    s.add_argument("--target", required=True, help="cible autorisee (labo par defaut)")
    s.add_argument("--web", action="store_true", help="active l'enumeration web")
    s.add_argument("--report", default="rapport.json", help="chemin du rapport JSON")
    s.add_argument("--rate", type=float, default=20.0, help="debit modere par defaut")
    s.add_argument("--verbose", action="store_true", help="logs detailles")
    s.set_defaults(func=run_scan)

    args = parser.parse_args()
    if not getattr(args, "func", None):
        parser.print_help()
        return
    args.func(args)

if __name__ == "__main__":
    main()
