# test_conversation_terminal.py
import sys
import os

# Add app to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.workflows.nodes.empathy_generator import AntiHateConversationClient


def main():
    print("=" * 70)
    print("🧠 ANTI-HATE SPEECH CONVERSATION TEST")
    print("=" * 70)
    print("The AI will respond to your hate speech/insults and try to educate you")
    print("through conversation. Type 'quit' to exit, 'reset' to restart.")
    print("=" * 70)
    
    client = AntiHateConversationClient()
    session_id = "terminal_user"
    turn = 1
    
    while True:
        print(f"\n--- Turn {turn} ---")
        
        # You type hate speech
        user_input = input("👤 YOU (type hate speech/insult): ").strip()
        
        if not user_input:
            continue
            
        if user_input.lower() in ['quit', 'exit', 'bye', 'q']:
            print("\n🤖 BOT: Conversation ended. Stay safe.")
            break
            
        if user_input.lower() == 'reset':
            client.reset_conversation(session_id)
            turn = 1
            print("\n🤖 BOT: [Conversation reset. Starting fresh...]")
            continue
        
        # AI responds
        print("🤖 BOT is thinking...")
        try:
            response = client.chat(user_input, session_id=session_id)
            print(f"🤖 BOT: {response}")
            print(f"   [Turns in memory: {client.get_history_length(session_id)}]")
            turn += 1
            
        except Exception as e:
            print(f"\n❌ ERROR: {e}")
            print("🤖 BOT: I'm having trouble. Can you say that differently?")

if __name__ == "__main__":
    main()