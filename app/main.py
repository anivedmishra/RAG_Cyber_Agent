"""
Cybersecurity Awareness RAG Agent — Interactive CLI
"""
import sys
from colorama import Fore, Style, init
from app.agent import RAGAgent

init(autoreset=True)

def print_banner():
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}🔐  CYBERSECURITY AWARENESS RAG AGENT{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
    print(f"{Fore.YELLOW}Ask questions about cybersecurity threats, best practices,")
    print(f"phishing, passwords, data protection, and more.{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}Type 'exit' or 'quit' to stop{Style.RESET_ALL}\n")

def format_sources(sources):
    if not sources:
        return ""
    unique = {}
    for src in sources:
        key = src["source"]
        if key not in unique:
            unique[key] = []
        unique[key].append(src["page"])
    return "\n".join(
        f"📄 {src} (page/section: {', '.join(map(str, sorted(set(pages))))})"
        for src, pages in unique.items()
    )

def main():
    print_banner()
    print(f"{Fore.YELLOW}🔧 Loading cybersecurity knowledge base...{Style.RESET_ALL}")
    try:
        agent = RAGAgent()
        print(f"{Fore.GREEN}✅ Agent ready!{Style.RESET_ALL}\n")
    except Exception as e:
        print(f"{Fore.RED}❌ Error: {e}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}💡 Run ingestion first: python app/ingest.py{Style.RESET_ALL}")
        sys.exit(1)

    while True:
        print(f"{Fore.CYAN}{'─'*60}{Style.RESET_ALL}")
        question = input(f"{Fore.GREEN}❓ Your question: {Style.RESET_ALL}").strip()

        if question.lower() in ["exit", "quit", "q"]:
            print(f"\n{Fore.CYAN}👋 Stay secure!{Style.RESET_ALL}\n")
            break
        if not question:
            continue

        print(f"\n{Fore.YELLOW}🤔 Searching knowledge base...{Style.RESET_ALL}\n")
        try:
            result = agent.query(question)
            print(f"{Fore.CYAN}💡 Answer:{Style.RESET_ALL}")
            print(f"{Fore.WHITE}{result['answer']}{Style.RESET_ALL}\n")
            if result["sources"]:
                print(f"{Fore.CYAN}📚 Sources:{Style.RESET_ALL}")
                print(f"{Fore.YELLOW}{format_sources(result['sources'])}{Style.RESET_ALL}\n")
        except Exception as e:
            print(f"{Fore.RED}❌ Error: {e}{Style.RESET_ALL}\n")

if __name__ == "__main__":
    main()
