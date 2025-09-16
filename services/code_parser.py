import tree_sitter
from tree_sitter import Language, Parser
import os
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

class CodeParser:
    def __init__(self):
        self.parsers = {}
        self._load_languages()
    
    def _load_languages(self):
        """Load tree-sitter languages"""
        try:
            # Try to load from installed packages
            self.parsers['python'] = Language('tree_sitter_python', 'python')
            self.parsers['javascript'] = Language('tree_sitter_javascript', 'javascript')
            self.parsers['typescript'] = Language('tree_sitter_typescript', 'typescript')
            self.parsers['java'] = Language('tree_sitter_java', 'java')
            self.parsers['cpp'] = Language('tree_sitter_cpp', 'cpp')
            self.parsers['go'] = Language('tree_sitter_go', 'go')
            self.parsers['rust'] = Language('tree_sitter_rust', 'rust')
        except Exception as e:
            logger.warning(f"Could not load tree-sitter languages: {e}")
            # Fallback to basic parsing
            self.parsers = {}
    
    def get_language(self, file_extension: str) -> Optional[str]:
        """Get language name from file extension"""
        extension_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.jsx': 'javascript',
            '.ts': 'typescript',
            '.tsx': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.cc': 'cpp',
            '.cxx': 'cpp',
            '.hpp': 'cpp',
            '.h': 'cpp',
            '.go': 'go',
            '.rs': 'rust'
        }
        return extension_map.get(file_extension.lower())
    
    def parse_file(self, file_path: str, content: str) -> List[Dict[str, Any]]:
        """Parse a file and extract code symbols"""
        file_ext = Path(file_path).suffix
        language = self.get_language(file_ext)
        
        if not language or language not in self.parsers:
            return self._fallback_parse(content, file_path)
        
        try:
            parser = Parser()
            parser.set_language(self.parsers[language])
            tree = parser.parse(bytes(content, "utf8"))
            return self._extract_symbols(tree.root_node, content, file_path, language)
        except Exception as e:
            logger.error(f"Error parsing {file_path}: {e}")
            return self._fallback_parse(content, file_path)
    
    def _extract_symbols(self, node, content: str, file_path: str, language: str) -> List[Dict[str, Any]]:
        """Extract symbols from parsed AST"""
        symbols = []
        lines = content.split('\n')
        
        def traverse(node, depth=0):
            if node.type in self._get_symbol_types(language):
                symbol = self._create_symbol(node, content, file_path, language, lines)
                if symbol:
                    symbols.append(symbol)
            
            for child in node.children:
                traverse(child, depth + 1)
        
        traverse(node)
        return symbols
    
    def _get_symbol_types(self, language: str) -> List[str]:
        """Get symbol types for a language"""
        symbol_types = {
            'python': ['function_definition', 'class_definition', 'async_function_definition'],
            'javascript': ['function_declaration', 'class_declaration', 'method_definition', 'arrow_function'],
            'typescript': ['function_declaration', 'class_declaration', 'method_definition', 'arrow_function', 'interface_declaration', 'type_alias_declaration'],
            'java': ['method_declaration', 'class_declaration', 'interface_declaration'],
            'cpp': ['function_definition', 'class_specifier', 'namespace_definition'],
            'go': ['function_declaration', 'type_declaration', 'method_declaration'],
            'rust': ['function_item', 'struct_item', 'impl_item', 'trait_item']
        }
        return symbol_types.get(language, ['function', 'class'])
    
    def _create_symbol(self, node, content: str, file_path: str, language: str, lines: List[str]) -> Optional[Dict[str, Any]]:
        """Create a symbol object from AST node"""
        try:
            start_line = node.start_point[0] + 1
            end_line = node.end_point[0] + 1
            
            # Extract symbol name
            name = self._extract_name(node, content, language)
            if not name:
                return None
            
            # Get symbol type
            symbol_type = self._get_symbol_type(node.type, language)
            
            # Extract content
            symbol_content = '\n'.join(lines[start_line-1:end_line])
            
            # Extract parameters for functions
            parameters = self._extract_parameters(node, content, language)
            
            return {
                'file_path': file_path,
                'symbol_name': name,
                'symbol_type': symbol_type,
                'start_line': start_line,
                'end_line': end_line,
                'content': symbol_content,
                'parameters': parameters,
                'language': language
            }
        except Exception as e:
            logger.error(f"Error creating symbol: {e}")
            return None
    
    def _extract_name(self, node, content: str, language: str) -> Optional[str]:
        """Extract symbol name from node"""
        # This is a simplified implementation
        # In practice, you'd need language-specific logic
        for child in node.children:
            if child.type in ['identifier', 'type_identifier']:
                return content[child.start_byte:child.end_byte]
        return None
    
    def _get_symbol_type(self, node_type: str, language: str) -> str:
        """Map AST node type to symbol type"""
        type_mapping = {
            'function_definition': 'function',
            'async_function_definition': 'function',
            'class_definition': 'class',
            'function_declaration': 'function',
            'class_declaration': 'class',
            'method_definition': 'method',
            'arrow_function': 'function',
            'interface_declaration': 'interface',
            'type_alias_declaration': 'type',
            'method_declaration': 'method',
            'class_specifier': 'class',
            'namespace_definition': 'namespace',
            'function_item': 'function',
            'struct_item': 'struct',
            'impl_item': 'impl',
            'trait_item': 'trait'
        }
        return type_mapping.get(node_type, 'unknown')
    
    def _extract_parameters(self, node, content: str, language: str) -> List[str]:
        """Extract function parameters"""
        # Simplified parameter extraction
        # In practice, you'd need language-specific logic
        return []
    
    def _fallback_parse(self, content: str, file_path: str) -> List[Dict[str, Any]]:
        """Fallback parsing when tree-sitter is not available"""
        symbols = []
        lines = content.split('\n')
        
        # Simple regex-based parsing for common patterns
        import re
        
        # Python functions and classes
        if file_path.endswith('.py'):
            for i, line in enumerate(lines):
                # Function definitions
                func_match = re.match(r'def\s+(\w+)\s*\(', line)
                if func_match:
                    symbols.append({
                        'file_path': file_path,
                        'symbol_name': func_match.group(1),
                        'symbol_type': 'function',
                        'start_line': i + 1,
                        'end_line': i + 1,
                        'content': line,
                        'parameters': [],
                        'language': 'python'
                    })
                
                # Class definitions
                class_match = re.match(r'class\s+(\w+)', line)
                if class_match:
                    symbols.append({
                        'file_path': file_path,
                        'symbol_name': class_match.group(1),
                        'symbol_type': 'class',
                        'start_line': i + 1,
                        'end_line': i + 1,
                        'content': line,
                        'parameters': [],
                        'language': 'python'
                    })
        
        return symbols
