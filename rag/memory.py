from collections import defaultdict
from datetime import datetime

CONFIRMATION_WORDS = {
    "yes", "yess", "yep", "yeah", "yup",
    "sure", "okay", "ok", "ok!", "okay!",
    "alright", "go ahead", "go on", "continue",
    "tell me more", "please", "please do",
    "sounds good", "great", "perfect",
    "absolutely", "definitely", "of course",
}

CONFIRMATION_EMOJIS = {"👍", "✅", "👌", "🙏"}

EXPAND_WORDS = {
    "more", "details", "explain", "elaborate",
    "expand", "in detail", "explain more",
    "tell me more", "more info", "more details",
    "more information", "what else", "anything else",
    "keep going", "and", "also", "what about",
}

DENIAL_WORDS = {
    "no", "nope", "nah", "not really",
    "never mind", "nevermind", "skip",
    "something else", "different", "other",
    "change topic", "forget it",
}

SHORT_QUESTION_WORDS = {
    "what", "when", "where", "why", "how",
    "which", "who", "does", "do", "is",
    "are", "can", "will", "would", "could",
    "should", "has", "have",
}


def detect_intent(
    message: str,
    has_history: bool
) -> str:
    """
    Detect user intent from message.

    Returns:
    - 'confirmation'  → yes/okay/sure/thumbs up
    - 'expansion'     → more/details/explain
    - 'denial'        → no/skip/something else
    - 'new_query'     → fresh question
    - 'continuation'  → pronoun-based follow-up
    """
    msg = message.lower().strip()
    msg_clean = msg.strip(".,!?;:'\"")

    # Check confirmation
    if msg_clean in CONFIRMATION_WORDS:
        return "confirmation"

    # Check emoji confirmation
    if any(e in message for e in CONFIRMATION_EMOJIS):
        return "confirmation"

    # Check expansion
    if msg_clean in EXPAND_WORDS:
        return "expansion"

    # Multi-word expansion phrases
    if any(
        phrase in msg
        for phrase in [
            "tell me more", "more details",
            "more info", "explain more",
            "in detail", "more about"
        ]
    ):
        return "expansion"

    # Check denial
    if msg_clean in DENIAL_WORDS:
        return "denial"

    # Check if it starts with question word
    first_word = msg.split()[0] if msg.split() else ""
    if first_word in SHORT_QUESTION_WORDS:
        return "new_query"

    # Check pronouns → continuation
    pronouns = [
        " it ", " its ", " they ", " their ",
        " those ", " that ", " these ", " this ",
        " the same ", "in it", "for it",
        "of it", "for those", "those switches",
        "that model", "that switch"
    ]
    padded = f" {msg} "
    if any(p in padded for p in pronouns) and has_history:
        return "continuation"

    # Default: treat as new query
    return "new_query"


class ConversationMemory:
    """
    Per-user conversation memory with intent tracking.
    Key = phone number or user_id
    """

    def __init__(self, max_history: int = 6):
        self.max_history = max_history
        self.conversations: dict = defaultdict(list)
        self.last_active: dict = {}
        self.last_intent: dict = {}
        self.pending_followup: dict = {}

    def add_message(
        self,
        user_id: str,
        question: str,
        answer: str
    ):
        self.conversations[user_id].append({
            "role": "user",
            "content": question,
            "timestamp": datetime.now().isoformat()
        })
        self.conversations[user_id].append({
            "role": "assistant",
            "content": answer,
            "timestamp": datetime.now().isoformat()
        })

        max_msgs = self.max_history * 2
        if len(self.conversations[user_id]) > max_msgs:
            self.conversations[user_id] = (
                self.conversations[user_id][-max_msgs:]
            )

        self.last_active[user_id] = (
            datetime.now().isoformat()
        )

    def get_history_string(
        self,
        user_id: str
    ) -> str:
        messages = self.conversations[user_id]
        if not messages:
            return "No previous conversation."

        lines = []
        for msg in messages:
            role = (
                "User"
                if msg["role"] == "user"
                else "Assistant"
            )
            lines.append(f"{role}: {msg['content']}")
        return "\n".join(lines)

    def get_last_topic(
        self,
        user_id: str
    ) -> str:
        messages = self.conversations[user_id]
        if not messages:
            return ""

        products = [
            "C3500", "C3000", "E3000", "C2000",
            "E2000", "E1100", "E300", "E100"
        ]

        recent = " ".join([
            m["content"] for m in messages[-6:]
        ])

        for product in products:
            if product.lower() in recent.lower():
                return product

        return ""

    def get_last_question(
        self,
        user_id: str
    ) -> str:
        for msg in reversed(
            self.conversations[user_id]
        ):
            if msg["role"] == "user":
                return msg["content"]
        return ""

    def get_last_answer(
        self,
        user_id: str
    ) -> str:
        for msg in reversed(
            self.conversations[user_id]
        ):
            if msg["role"] == "assistant":
                return msg["content"]
        return ""

    def has_history(self, user_id: str) -> bool:
        return len(self.conversations[user_id]) > 0

    def set_pending_followup(
        self,
        user_id: str,
        followup: str
    ):
        """Store the follow-up question shown to user"""
        self.pending_followup[user_id] = followup

    def get_pending_followup(
        self,
        user_id: str
    ) -> str:
        return self.pending_followup.get(user_id, "")

    def resolve_message(
        self,
        user_id: str,
        message: str
    ) -> tuple[str, str]:
        """
        Main entry point for message processing.

        Returns:
        - (enriched_question, intent)

        Intent drives HOW we answer:
        - confirmation → answer pending followup
        - expansion    → elaborate on last answer
        - denial       → ask what they want instead
        - continuation → resolve pronouns
        - new_query    → fresh retrieval
        """
        has_hist = self.has_history(user_id)
        intent = detect_intent(message, has_hist)

        last_topic = self.get_last_topic(user_id)
        last_q = self.get_last_question(user_id)
        last_a = self.get_last_answer(user_id)
        pending = self.get_pending_followup(user_id)

        topic_str = (
            f"the {last_topic} switch"
            if last_topic
            else "the previously discussed product"
        )

        if intent == "confirmation":
            if pending:
                enriched = (
                    f"{pending} "
                    f"(user confirmed interest, "
                    f"focus on {last_topic})"
                )
            else:
                enriched = (
                    f"Please elaborate in detail "
                    f"about {topic_str}. "
                    f"User confirmed interest in: "
                    f"'{last_q}'"
                )
            return enriched, intent

        if intent == "expansion":
            enriched = (
                f"Provide more detailed information "
                f"about {topic_str}. "
                f"Previous answer was: {last_a[:300]}"
            )
            return enriched, intent

        if intent == "denial":
            enriched = (
                f"User said no to '{last_q}'. "
                f"Ask what they would like to know "
                f"about COMMANDO Networks products instead."
            )
            return enriched, intent

        if intent == "continuation":
            enriched = self._resolve_pronouns(
                message, last_topic
            )
            return enriched, intent

        # new_query — return as-is
        return message, intent

    def _resolve_pronouns(
        self,
        question: str,
        last_topic: str
    ) -> str:
        """Replace pronouns with actual product name"""
        if not last_topic:
            return question

        q = question.lower().strip()

        replacements = {
            " it ": f" {last_topic} ",
            " its ": f" {last_topic}'s ",
            " they ": f" {last_topic} ",
            " their ": f" {last_topic}'s ",
            " those ": f" {last_topic} ",
            " that ": f" {last_topic} ",
            " these ": f" {last_topic} ",
            " the same ": f" {last_topic} ",
            " this ": f" {last_topic} ",
            " in it": f" in {last_topic}",
            " for it": f" for {last_topic}",
            " of it": f" of {last_topic}",
            "in it?": f"in {last_topic}?",
            "for those": f"for {last_topic}",
            "in those": f"in {last_topic}",
            "of those": f"of {last_topic}",
            "those switches": f"{last_topic} switches",
            "those models": f"{last_topic} models",
            "that switch": f"the {last_topic} switch",
            "that model": f"the {last_topic} model",
            "the switch": f"the {last_topic} switch",
            "budget for": f"budget for {last_topic}",
        }

        enriched = f" {q} "
        for pronoun, replacement in replacements.items():
            enriched = enriched.replace(
                pronoun, replacement
            )

        enriched = enriched.strip()

        if last_topic.lower() not in enriched.lower():
            enriched = (
                f"{question} "
                f"(specifically about {last_topic})"
            )

        return enriched

    def clear_history(self, user_id: str):
        self.conversations[user_id] = []
        self.pending_followup[user_id] = ""
        self.last_intent[user_id] = ""
        print(f"Cleared history for {user_id}")

    def get_active_users(self) -> list:
        return list(self.conversations.keys())


memory_store = ConversationMemory(max_history=6)