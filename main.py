from core.orchestrator import Orchestrator


def main():
    print("=" * 58)
    print("          AI FINTECH — INVESTMENT INTELLIGENCE")
    print("=" * 58)

    ticker = input("Enter stock ticker (e.g. MSFT): ").strip()
    horizon = input("Investment horizon (Short/Medium/Long term): ").strip() or "Long term"
    risk_profile = input("Risk profile (Conservative/Moderate/Aggressive): ").strip() or "Moderate"

    try:
        system = Orchestrator()
        results = system.analyze(
            ticker=ticker,
            horizon=horizon,
            risk_profile=risk_profile,
            progress_callback=print,
        )
        print("\n" + "=" * 58)
        print("FINAL INVESTMENT INTELLIGENCE REPORT")
        print("=" * 58)
        print(results["final_report"])
    except Exception as exc:
        print(f"\nApplication error: {exc}")


if __name__ == "__main__":
    main()
