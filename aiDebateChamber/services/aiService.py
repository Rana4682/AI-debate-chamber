import requests
import json
import random
import time

class DebateConductor:
    def __init__(self):
        # We enforce local Ollama default port for maximum data privacy
        self.ollama_url = "http://localhost:11434/api/generate"
        self.debate_history = []
        # INTERN TASK: Select a lightweight model like 'mistral' or 'llama3'
        self.model = "llama3.2:3b"  
        
        print(f" DebateConductor initialized with model: {self.model}")
        self._check_ollama()
    
    def _check_ollama(self):
        """Check if Ollama server is running."""
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=2)
            if response.status_code == 200:
                print(" Ollama server is running")
            else:
                print(" Ollama server responded but with error")
        except:
            print(" Ollama server not running!")
            print("   Please start Ollama: 'ollama serve' in a new terminal")

    def generate_agent_a_response(self, topic):
        """
        Agent A fiercely DEFENDS the topic.
        """
        # --- INTERN CODE GOES HERE ---
        # 1. Build the System Prompt assigning a specific persona.
        # 2. Extract self.debate_history and format it into the prompt.
        # 3. Use requests.post() to send the payload to self.ollama_url
        # 4. Parse the JSON response stream from Ollama.
        
        print("🤖 Agent A (Advocate) is thinking...")
        
        # Get context from debate history
        context = self._get_context()
        
        # Build the system prompt for Agent A (The Advocate)
        prompt = f"""You are Agent A, The Advocate, in a formal debate.

TOPIC: {topic}

YOUR STANCE: You are arguing FOR this topic with strong, logical evidence.

PERSONALITY: 
- Confident and persuasive
- Uses historical data and facts
- Professional but passionate

RULES:
1. Be confident and use logical reasoning
2. Cite facts, statistics, and examples
3. Address the opponent's points if provided
4. Keep response to 2-3 paragraphs

PREVIOUS EXCHANGES:
{context if context else "This is the opening statement of the debate."}

Now provide your Advocate argument (2-3 paragraphs):
"""
        
        # Send to Ollama
        response = self._query_ollama(prompt)
        
        # Save to history
        self.debate_history.append({
            'agent': 'A',
            'text': response,
            'timestamp': time.time()
        })
        
        return response

    def generate_agent_b_response(self, topic):
        """
        Agent B fiercely CHALLENGES the topic.
        """
        # --- INTERN CODE GOES HERE ---
        # 1. Build the System Prompt.
        # 2. Execute the REST POST request to Ollama locally.
        
        print("🤖 Agent B (Challenger) is thinking...")
        
        # Get context from debate history
        context = self._get_context()
        
        # Build the system prompt for Agent B (The Challenger)
        prompt = f"""You are Agent B, The Challenger, in a formal debate.

TOPIC: {topic}

YOUR STANCE: You are arguing AGAINST this topic with strong counter-evidence.

PERSONALITY:
- Critical and analytical
- Focuses on risks and contradictions
- Points out logical flaws

RULES:
1. Be critical and analytical
2. Point out flaws in the opponent's reasoning
3. Use counter-examples and data
4. Keep response to 2-3 paragraphs

PREVIOUS EXCHANGES:
{context if context else "This is the opening counter-statement."}

Now provide your Challenger counter-argument (2-3 paragraphs):
"""
        
        # Send to Ollama
        response = self._query_ollama(prompt)
        
        # Save to history
        self.debate_history.append({
            'agent': 'B',
            'text': response,
            'timestamp': time.time()
        })
        
        return response
    
    def _get_context(self):
        """Get recent conversation history for context (MEMORY)."""
        if not self.debate_history:
            return None
        
        # Get last 4 exchanges for context
        recent = self.debate_history[-4:]
        context_parts = []
        for entry in recent:
            agent_name = "Advocate" if entry['agent'] == 'A' else "Challenger"
            context_parts.append(f"{agent_name}: {entry['text']}")
        
        return "\n\n".join(context_parts)
    
    def _query_ollama(self, prompt, temperature=0.8):
        """Send query to Ollama and get response."""
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "temperature": temperature,
                "max_tokens": 300,
                "top_p": 0.9
            }
            
            response = requests.post(
                self.ollama_url,
                json=payload,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('response', '').strip()
            else:
                print(f"❌ Ollama error: {response.status_code}")
                return self._get_fallback()
                
        except requests.exceptions.Timeout:
            print("⏰ Ollama request timed out")
            return self._get_fallback()
        except Exception as e:
            print(f"❌ Error querying Ollama: {e}")
            return self._get_fallback()
    
    def _get_fallback(self):
        """Fallback responses when Ollama is unavailable."""
        fallbacks = [
            "Based on the evidence, I maintain my position that this argument requires careful analysis.",
            "I would counter that point by emphasizing the need to look at the broader context.",
            "While I acknowledge the counter-argument, the data strongly supports my position.",
            "This is a complex issue that requires nuanced consideration of all factors."
        ]
        return random.choice(fallbacks)
    
    def reset_conversation(self):
        """Reset the conversation history."""
        self.debate_history = []
        print("🔄 Debate history reset")