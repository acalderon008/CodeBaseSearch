import openai
from typing import List, Optional
from config import settings
import asyncio
import logging

logger = logging.getLogger(__name__)

class OpenAIService:
    def __init__(self):
        self.client = openai.AsyncOpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url
        )
        self.model = settings.openai_model
        self.embedding_model = settings.embedding_model
    
    async def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Get embeddings for a list of texts"""
        try:
            response = await self.client.embeddings.create(
                model=self.embedding_model,
                input=texts
            )
            return [embedding.embedding for embedding in response.data]
        except Exception as e:
            logger.error(f"Error getting embeddings: {e}")
            raise
    
    async def get_embedding(self, text: str) -> List[float]:
        """Get embedding for a single text"""
        embeddings = await self.get_embeddings([text])
        return embeddings[0]
    
    async def generate_summary(self, code: str, symbol_type: str, symbol_name: str) -> str:
        """Generate a summary for a code symbol"""
        try:
            prompt = f"""
            Analyze this {symbol_type} named '{symbol_name}' and provide a concise summary.
            Include:
            1. What it does
            2. Key inputs/outputs
            3. Side effects
            4. Dependencies
            
            Code:
            {code}
            
            Summary:
            """
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert code analyzer. Provide concise, accurate summaries of code functions and classes."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=300,
                temperature=0.1
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return f"Summary unavailable for {symbol_name}"
    
    async def analyze_complexity(self, code: str, symbol_type: str) -> dict:
        """Analyze code complexity metrics"""
        try:
            prompt = f"""
            Analyze this {symbol_type} and provide complexity metrics in JSON format:
            {{
                "cyclomatic_complexity": number,
                "lines_of_code": number,
                "nesting_depth": number,
                "parameter_count": number,
                "fan_in": number,
                "fan_out": number
            }}
            
            Code:
            {code}
            """
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a code complexity analyzer. Return only valid JSON with the requested metrics."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200,
                temperature=0.1
            )
            
            import json
            return json.loads(response.choices[0].message.content.strip())
        except Exception as e:
            logger.error(f"Error analyzing complexity: {e}")
            return {
                "cyclomatic_complexity": 1,
                "lines_of_code": len(code.split('\n')),
                "nesting_depth": 1,
                "parameter_count": 0,
                "fan_in": 0,
                "fan_out": 0
            }
    
    async def extract_dependencies(self, code: str, language: str) -> List[str]:
        """Extract dependencies from code"""
        try:
            prompt = f"""
            Extract all function calls, method calls, and imports from this {language} code.
            Return as a JSON array of strings.
            
            Code:
            {code}
            """
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a code dependency extractor. Return only a JSON array of dependency names."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200,
                temperature=0.1
            )
            
            import json
            return json.loads(response.choices[0].message.content.strip())
        except Exception as e:
            logger.error(f"Error extracting dependencies: {e}")
            return []
    
    async def explain_code_flow(self, symbols: List[dict], query: str) -> str:
        """Explain how code symbols work together to answer a query"""
        try:
            symbol_descriptions = []
            for symbol in symbols:
                desc = f"File: {symbol['file_path']}\nFunction: {symbol['symbol_name']}\n{symbol.get('summary', 'No summary available')}\n"
                symbol_descriptions.append(desc)
            
            prompt = f"""
            Based on these code symbols, explain how they work together to answer this query: "{query}"
            
            Code symbols:
            {chr(10).join(symbol_descriptions)}
            
            Provide a clear, step-by-step explanation of the code flow.
            """
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert code explainer. Provide clear, step-by-step explanations of how code works."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.2
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"Error explaining code flow: {e}")
            return "Unable to generate explanation"
