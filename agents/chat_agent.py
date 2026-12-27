from agents.base_agent import BaseAgent


class ChatAgent(BaseAgent):
    """Optional conversational assistant; does not force a stock analysis run.

    OOP: this subclass reuses BaseAgent through INHERITANCE while implementing
    a separate execute() behaviour for conversational questions.
    """

    def execute(self, task):
        context = task.get("analysis_context") or "No stock analysis has been run in this session."
        history = task.get("chat_history", [])[-10:]
        transcript = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in history)
        answer = self.ask_ai(
            "You are the conversational assistant inside an educational AI FinTech investment research app. "
            "Speak in simple everyday language, explain every finance term, and answer the user's actual question. "
            "If no analysis context exists, provide general educational information and ask for a ticker only if needed. "
            "Never fabricate live prices, claim certainty, guarantee returns, or issue personalized buy/sell instructions. "
            "When discussing a completed report, refer only to its supplied evidence and state its limitations. "
            "Distinguish general education from individualized financial advice.",
            f"CURRENT ANALYSIS CONTEXT:\n{context}\n\nRECENT CHAT:\n{transcript}\n\nUSER MESSAGE:\n{task['message']}",
            max_completion_tokens=1200,
        )
        return {"reply": answer}
