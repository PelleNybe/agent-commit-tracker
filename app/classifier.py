class PrClassifier:
    @staticmethod
    def classify(ai_context: dict) -> list[str]:
        """
        Maps keywords from AI context (Type and Instruction) to GitHub labels.
        Returns a list of label names.
        """
        labels = set()

        c_type = ai_context.get('conversation_type', '').lower()
        instruction = ai_context.get('instruction', '').lower()

        combined_text = f"{c_type} {instruction}"

        # Simple keyword mapping rules
        if 'bug' in combined_text or 'fix' in combined_text or 'error' in combined_text:
            labels.add('bug')
        if 'auth' in combined_text or 'login' in combined_text or 'security' in combined_text:
            labels.add('auth')
        if 'feature' in combined_text or 'add' in combined_text or 'new' in combined_text:
            labels.add('enhancement')
        if 'doc' in combined_text or 'readme' in combined_text:
            labels.add('documentation')
        if 'test' in combined_text:
            labels.add('testing')

        return list(labels)
