from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from services.aiService import DebateConductor
from services.mlJudge import DebateRegressionJudge
import os

app = Flask(__name__)
CORS(app)

# System Modules
conductor = DebateConductor()
ml_judge = DebateRegressionJudge()

# Constants
MAX_ROUNDS = 10  #  Debate 10 rounds ke baad end hogi

# Debate state
debate_state = {
    'active': False,
    'topic': '',
    'current_round': 0,
    'history': [],
    'last_speaker': None
}

# ============ FRONTEND ROUTES ============
@app.route('/')
def serve_index():
    """Serve the main application interface."""
    return send_from_directory('frontend', 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    """Serve static files (CSS, JS, assets)."""
    return send_from_directory('frontend', path)

# ============ DEBATE API ROUTES ============
@app.route('/api/debate/start', methods=['POST'])
def start_debate():
    """Initialize the debate."""
    data = request.json
    topic = data.get('topic', '')
    
    # Reset debate state
    debate_state['active'] = True
    debate_state['topic'] = topic
    debate_state['current_round'] = 1
    debate_state['history'] = []
    debate_state['last_speaker'] = None
    
    conductor.reset_conversation()
    
    # Generate opening statement from Agent A
    opening = conductor.generate_agent_a_response(topic)
    debate_state['history'].append({'speaker': 'A', 'text': opening})
    debate_state['last_speaker'] = 'A'
    
    return jsonify({
        "status": "active",
        "topic": topic,
        "message": opening,
        "speaker": "A",
        "round": debate_state['current_round']
    })

@app.route('/api/debate/next-turn', methods=['POST'])
def next_turn():
    """Trigger the next LLM agent to generate via Ollama."""
    try:
        #  Check if debate is complete (10 rounds)
        if debate_state['current_round'] >= MAX_ROUNDS:
            advocate_text = ' '.join([h['text'] for h in debate_state['history'] if h['speaker'] == 'A'])
            challenger_text = ' '.join([h['text'] for h in debate_state['history'] if h['speaker'] == 'B'])
            result = ml_judge.evaluate_debate(advocate_text, challenger_text)
            
            return jsonify({
                "complete": True,
                "winner": result['winner'],
                "advocate_score": result['advocate_score'],
                "challenger_score": result['challenger_score'],
                "message": " Debate Complete! ML Judge has spoken!"
            })
        
        data = request.json
        topic = data.get('topic', debate_state['topic'])
        last_speaker = data.get('last_speaker', debate_state['last_speaker'])
        
        # Determine next agent
        next_agent = 'B' if last_speaker == 'A' else 'A'
        
        # Get context from history (memory)
        context = "\n".join([f"{h['speaker']}: {h['text']}" for h in debate_state['history'][-4:]])
        
        # Generate response
        if next_agent == 'A':
            response = conductor.generate_agent_a_response(topic)
        else:
            response = conductor.generate_agent_b_response(topic)
        
        # Update state
        debate_state['history'].append({'speaker': next_agent, 'text': response})
        debate_state['last_speaker'] = next_agent
        
        if next_agent == 'A':
            debate_state['current_round'] += 1
        
        return jsonify({
            "agent": next_agent,
            "message": response,
            "round": debate_state['current_round']
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/debate/status', methods=['GET'])
def debate_status():
    """Get current debate status."""
    return jsonify({
        'active': debate_state['active'],
        'topic': debate_state['topic'],
        'current_round': debate_state['current_round'],
        'max_rounds': MAX_ROUNDS,
        'history_length': len(debate_state['history']),
        'last_speaker': debate_state['last_speaker']
    })

# ============ ML JUDGE API ROUTES ============
@app.route('/api/machine-learning/train', methods=['POST'])
def trigger_training():
    """Triggers the Scikit-Learn Regression Model Training Loop."""
    try:
        metrics = ml_judge.train_model()
        return jsonify({
            "status": "Training Completed",
            "metrics": metrics
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/machine-learning/evaluate', methods=['POST'])
def evaluate_debate():
    """Uses the Trained ML model to score the AI's arguments."""
    data = request.json
    advocate_text = data.get('advocate_text', '')
    challenger_text = data.get('challenger_text', '')
    
    # If no text provided, use debate history
    if not advocate_text and debate_state['history']:
        advocate_text = ' '.join([h['text'] for h in debate_state['history'] if h['speaker'] == 'A'])
    if not challenger_text and debate_state['history']:
        challenger_text = ' '.join([h['text'] for h in debate_state['history'] if h['speaker'] == 'B'])
    
    result = ml_judge.evaluate_debate(advocate_text, challenger_text)
    
    return jsonify({
        "winner": result['winner'],
        "advocate_score": result['advocate_score'],
        "challenger_score": result['challenger_score']
    })

@app.route('/api/machine-learning/predict', methods=['POST'])
def predict_single():
    """Predict score for a single argument."""
    try:
        data = request.json
        text = data.get('text', '').strip()
        if not text:
            return jsonify({'error': 'Text is required'}), 400
        
        score = ml_judge.predict_score(text)
        features = ml_judge.extract_NLP_features(text)
        
        return jsonify({
            'score': round(score, 2),
            'features': features
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============ ERROR HANDLERS ============
@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Resource not found'}), 404

@app.errorhandler(500)
def server_error(e):
    return jsonify({'error': 'Internal server error'}), 500

# ============ MAIN ============
if __name__ == '__main__':
    print("=" * 60)
    print(" AI Debate Chamber - Server Starting")
    print("=" * 60)
    print(" API Server: http://127.0.0.1:5000")
    print(" Frontend: http://127.0.0.1:5000")
    print(f" Max Rounds: {MAX_ROUNDS}")
    print("=" * 60)
    print(" Ensure Ollama is running: ollama serve")
    print("=" * 60)
    app.run(debug=True, port=5000)