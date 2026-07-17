import pandas as pd
import numpy as np
import re
import os
from textblob import TextBlob
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score

class DebateRegressionJudge:
    def __init__(self):
        self.model = None
        self.feature_names = [
            'word_count',
            'unique_words', 
            'avg_word_length',
            'punctuation_count',
            'complexity_score',
            'sentiment_polarity',
            'citation_count',
            'exclamation_count',      #  NEW
            'question_count',         #  NEW
            'capital_words',          #  NEW
            'argument_length',        #  NEW
            'word_diversity'          #  NEW
        ]
        
    def extract_NLP_features(self, text):
        """
        Machine Learning models require NUMBERS, not text.
        Convert the raw text into mathematical features.
        
        Why these features?
        - word_count: Longer arguments often have more substance
        - unique_words: Higher vocabulary diversity indicates sophistication
        - avg_word_length: Longer words often indicate technical depth
        - punctuation_count: Complex sentence structures show reasoning
        - complexity_score: Readability metric (higher = more complex)
        - sentiment_polarity: Emotional appeal impacts persuasiveness
        - citation_count: Evidence-based arguments are more convincing
        - exclamation_count: Emotional emphasis
        - question_count: Rhetorical engagement
        - capital_words: Emphasis on key points
        - argument_length: Overall depth
        - word_diversity: Vocabulary richness ratio
        """
        
        if not text:
            return {f: 0 for f in self.feature_names}
        
        # Basic text processing
        words = re.findall(r'\b\w+\b', text.lower())
        
        # Feature 1: Word count
        word_count = len(words)
        
        # Feature 2: Unique words (vocabulary richness)
        unique_words = len(set(words))
        
        # Feature 3: Average word length
        avg_word_length = np.mean([len(w) for w in words]) if words else 0
        
        # Feature 4: Punctuation count
        punctuation_count = len(re.findall(r'[.,!?;]', text))
        
        # Feature 5: Complexity score (combination of features)
        sentences = re.split(r'[.!?]+', text)
        avg_sentence_length = np.mean([len(re.findall(r'\b\w+\b', s)) for s in sentences if s.strip()]) if sentences else 0
        complexity_score = min(10, (avg_word_length * 0.3 + avg_sentence_length * 0.7) / 2)
        
        # Feature 6: Sentiment polarity using TextBlob
        blob = TextBlob(text)
        sentiment_polarity = blob.sentiment.polarity  # -1 to 1
        
        # Feature 7: Citation count (evidence-based reasoning)
        citation_patterns = [
            r'\d+%', r'\d+ million', r'\d+ billion',
            r'according to', r'study', r'research',
            r'report', r'data', r'statistics'
        ]
        citation_count = sum(len(re.findall(pattern, text, re.IGNORECASE)) 
                           for pattern in citation_patterns)
        
        #  NEW FEATURES
        exclamation_count = text.count('!')
        question_count = text.count('?')
        capital_words = sum(1 for w in words if w.isupper())
        argument_length = len(text)
        word_diversity = unique_words / word_count if word_count > 0 else 0
        
        return {
            "word_count": word_count,
            "unique_words": unique_words,
            "avg_word_length": avg_word_length,
            "punctuation_count": punctuation_count,
            "complexity_score": complexity_score,
            "sentiment_polarity": sentiment_polarity,
            "citation_count": citation_count,
            "exclamation_count": exclamation_count,
            "question_count": question_count,
            "capital_words": capital_words,
            "argument_length": argument_length,
            "word_diversity": word_diversity
        }

    def train_model(self, dataset_path='data/historical_debates.csv'):
        """
        Trains the Regression Model to score debates perfectly based on human data.
        
        Why RandomForestRegressor?
        - Handles non-linear relationships well
        - Robust to outliers
        - Provides feature importance insights
        - Works well with small datasets
        """
        print(f"Loading dataset from {dataset_path}...")
        
        # Create sample data if file doesn't exist
        if not os.path.exists(dataset_path):
            print(" Creating sample training data...")
            self._create_sample_data(dataset_path)
        
        # 1. Load the CSV using pandas
        df = pd.read_csv(dataset_path)
        
        # 2. Iterate through the text, run extract_NLP_features
        X = []
        y = []
        
        for idx, row in df.iterrows():
            features = self.extract_NLP_features(row['argument_text'])
            X.append([features[f] for f in self.feature_names])
            y.append(row['persuasiveness_score'])
        
        X = np.array(X)
        y = np.array(y)
        
        # 4. Use train_test_split() to hold back 25% of the data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=42
        )
        
        # 5. Initialize RandomForestRegressor and fit
        self.model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            random_state=42,
            n_jobs=-1
        )
        self.model.fit(X_train, y_train)
        
        # 6. Predict on test set and calculate metrics
        y_pred = self.model.predict(X_test)
        mse = mean_squared_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        print(f" Model trained! MSE: {mse:.4f}, R²: {r2:.4f}")
        
        # Feature importance
        importance = dict(zip(self.feature_names, self.model.feature_importances_))
        print(" Feature Importance:")
        for feature, imp in sorted(importance.items(), key=lambda x: x[1], reverse=True):
            print(f"   {feature}: {imp:.3f}")
        
        return {"mse": mse, "r2_score": r2}
    
    def _create_sample_data(self, filepath):
        """Create sample training data if file doesn't exist."""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        sample_data = [
            ("AI will create more jobs than it destroys based on historical precedent. The World Economic Forum projects 97 million new AI jobs by 2027, which is a net positive for the global economy.", 8.5),
            ("Automation always leads to job displacement in the short term. Workers in manufacturing and administrative roles are already being replaced by AI systems that can do their jobs faster.", 6.8),
            ("The World Economic Forum projects 97 million new AI jobs by 2027 while displacing only 85 million. That is a net gain of 12 million jobs.", 9.0),
            ("Workers lack time to reskill for AI-driven roles. The transition period is too short for meaningful retraining programs.", 6.2),
            ("Creative professions remain safe from AI automation. AI fundamentally cannot replicate human creativity, empathy, or ethical judgment.", 7.5),
            ("GPT-4 passed the bar exam in the 90th percentile. AI is now capable of complex reasoning tasks previously thought to be exclusively human.", 8.8),
            ("Re-skilling programs have only 10% success rate according to MIT research. Most displaced workers cannot successfully transition to higher-paying roles.", 7.0),
            ("AI advancement is happening exponentially faster than previous industrial revolutions. The pace of change is unprecedented.", 8.2),
            ("Countries investing in AI education see lower unemployment rates. Singapore and Estonia are prime examples of successful AI integration.", 8.1),
            ("Generative AI will automate 300 million jobs by 2030 according to Goldman Sachs. White-collar workers are directly in the crosshairs.", 8.7),
        ]
        
        import csv
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['argument_text', 'persuasiveness_score'])
            writer.writerows(sample_data)
        
        print(f" Sample data created at: {filepath}")

    def predict_score(self, text):
        """
        This is called live during the AI debate to judge the LLM's argument.
        """
        if self.model is None:
            print(" Model not trained. Training with sample data...")
            self.train_model()
            
        # 1. Extract variables via self.extract_NLP_features(text)
        features = self.extract_NLP_features(text)
        
        # 2. Convert to shape [1, n_features]
        X = np.array([[features[f] for f in self.feature_names]])
        
        # 3. score = self.model.predict(features)
        score = self.model.predict(X)[0]
        
        return max(1, min(10, score))  # Clamp to 1-10 range
    
    def evaluate_debate(self, advocate_text, challenger_text):
        """
        Evaluate both sides and determine winner.
        Returns ORIGINAL result - no artificial manipulation.
        """
        advocate_score = self.predict_score(advocate_text)
        challenger_score = self.predict_score(challenger_text)
        
        # ORIGINAL - No artificial difference
        if advocate_score > challenger_score:
            winner = "Agent A (The Advocate)"
        elif challenger_score > advocate_score:
            winner = "Agent B (The Challenger)"
        else:
            winner = "Tie"
        
        return {
            'advocate_score': round(advocate_score, 2),
            'challenger_score': round(challenger_score, 2),
            'winner': winner,
            'difference': round(abs(advocate_score - challenger_score), 2)
        }