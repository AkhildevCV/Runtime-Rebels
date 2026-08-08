from __future__ import annotations

from pathlib import Path
from typing import Optional

try:
    from backend.app.state.models import (
        CodeAnalysisResult,
        CodeCall,
        CodeSymbol,
    )
except ModuleNotFoundError:
    from app.state.models import (
        CodeAnalysisResult,
        CodeCall,
        CodeSymbol,
    )


class TreeSitterAnalyzer:
    """
    AST/code analyzer based on Tree-sitter.

    Supported languages in this implementation:
        Python
        JavaScript
        TypeScript
    """

    def __init__(self):
        self._parsers: dict[str, object] = {}

        self._load_parsers()

    # ========================================================
    # Parser loading
    # ========================================================

    def _load_parsers(self) -> None:

        try:
            from tree_sitter import Language, Parser

            self._Language = Language
            self._Parser = Parser

        except ImportError as exc:

            raise RuntimeError(
                "Tree-sitter is not installed. "
                "Install tree-sitter and language packages."
            ) from exc

        self._register_python()
        self._register_javascript()
        self._register_typescript()

    def _register_python(self) -> None:

        try:
            import tree_sitter_python

            language = self._Language(
                tree_sitter_python.language()
            )

            self._parsers["python"] = (
                self._Parser(language)
            )

        except ImportError:
            pass

    def _register_javascript(self) -> None:

        try:
            import tree_sitter_javascript

            language = self._Language(
                tree_sitter_javascript.language()
            )

            self._parsers["javascript"] = (
                self._Parser(language)
            )

        except ImportError:
            pass

    def _register_typescript(self) -> None:

        try:
            import tree_sitter_typescript

            language = self._Language(
                tree_sitter_typescript.language_typescript()
            )

            self._parsers["typescript"] = (
                self._Parser(language)
            )

        except ImportError:
            pass

    # ========================================================
    # Public API
    # ========================================================

    def analyze_repository(
        self,
        repository_path: str,
        files: list[str],
    ) -> CodeAnalysisResult:

        languages = []

        for file_path in files:

            language = self.detect_language(
                file_path
            )

            if language:
                languages.append(language)

        primary_language = (
            max(
                set(languages),
                key=languages.count,
            )
            if languages
            else "unknown"
        )

        result = CodeAnalysisResult(
            language=primary_language,
            files_analyzed=0,
        )

        for relative_path in files:

            language = self.detect_language(
                relative_path
            )

            if not language:
                continue

            if language not in self._parsers:
                result.warnings.append(
                    f"No Tree-sitter parser for "
                    f"{language}: {relative_path}"
                )
                continue

            path = (
                Path(repository_path)
                / relative_path
            )

            if not path.exists():
                continue

            try:
                text = path.read_text(
                    encoding="utf-8"
                )

            except (
                UnicodeDecodeError,
                OSError,
            ) as exc:

                result.warnings.append(
                    f"Could not read "
                    f"{relative_path}: {exc}"
                )
                continue

            parsed = self.analyze_file(
                text=text,
                relative_path=relative_path,
                language=language,
            )

            result.files_analyzed += 1

            result.symbols.extend(
                parsed.symbols
            )

            result.calls.extend(
                parsed.calls
            )

            result.imports.extend(
                parsed.imports
            )

            result.warnings.extend(
                parsed.warnings
            )

        return result

    def analyze_file(
        self,
        text: str,
        relative_path: str,
        language: str,
    ) -> CodeAnalysisResult:

        result = CodeAnalysisResult(
            language=language,
            files_analyzed=1,
        )

        parser = self._parsers.get(
            language
        )

        if parser is None:
            result.warnings.append(
                f"Unsupported language: {language}"
            )
            return result

        source_bytes = text.encode(
            "utf-8"
        )

        tree = parser.parse(
            source_bytes
        )

        root = tree.root_node

        self._walk(
            node=root,
            source=source_bytes,
            relative_path=relative_path,
            language=language,
            result=result,
            current_symbol=None,
        )

        return result

    # ========================================================
    # AST traversal
    # ========================================================

    def _walk(
        self,
        node,
        source: bytes,
        relative_path: str,
        language: str,
        result: CodeAnalysisResult,
        current_symbol: Optional[str],
    ) -> None:

        node_type = node.type

        symbol_name = (
            self._extract_name(
                node,
                source,
            )
        )

        if self._is_function(node_type, language):

            if symbol_name:

                result.symbols.append(
                    CodeSymbol(
                        name=symbol_name,
                        symbol_type=(
                            "METHOD"
                            if current_symbol
                            else "FUNCTION"
                        ),
                        file_path=relative_path,
                        line_start=(
                            node.start_point.row + 1
                        ),
                        line_end=(
                            node.end_point.row + 1
                        ),
                        language=language,
                    )
                )

                current_symbol = symbol_name

        elif self._is_class(node_type, language):

            if symbol_name:

                result.symbols.append(
                    CodeSymbol(
                        name=symbol_name,
                        symbol_type="CLASS",
                        file_path=relative_path,
                        line_start=(
                            node.start_point.row + 1
                        ),
                        line_end=(
                            node.end_point.row + 1
                        ),
                        language=language,
                    )
                )

                current_symbol = symbol_name

        if self._is_import(node_type, language):

            text = self._node_text(
                node,
                source,
            )

            if text:
                result.imports.append(
                    text
                )

        if self._is_call(node_type, language):

            callee = self._extract_call_name(
                node,
                source,
            )

            if callee:

                result.calls.append(
                    CodeCall(
                        caller=(
                            current_symbol
                            or "<module>"
                        ),
                        callee=callee,
                        file_path=relative_path,
                        line=(
                            node.start_point.row + 1
                        ),
                        resolved=False,
                    )
                )

        for child in node.children:

            self._walk(
                node=child,
                source=source,
                relative_path=relative_path,
                language=language,
                result=result,
                current_symbol=current_symbol,
            )

    # ========================================================
    # Node detection
    # ========================================================

    def _is_function(
        self,
        node_type: str,
        language: str,
    ) -> bool:

        if language == "python":
            return node_type in {
                "function_definition",
            }

        if language in {
            "javascript",
            "typescript",
        }:
            return node_type in {
                "function_declaration",
                "function",
                "method_definition",
                "arrow_function",
            }

        return False

    def _is_class(
        self,
        node_type: str,
        language: str,
    ) -> bool:

        if language == "python":
            return node_type == "class_definition"

        if language in {
            "javascript",
            "typescript",
        }:
            return node_type == "class_declaration"

        return False

    def _is_import(
        self,
        node_type: str,
        language: str,
    ) -> bool:

        if language == "python":
            return node_type in {
                "import_statement",
                "import_from_statement",
            }

        if language in {
            "javascript",
            "typescript",
        }:
            return node_type in {
                "import_statement",
            }

        return False

    def _is_call(
        self,
        node_type: str,
        language: str,
    ) -> bool:

        return node_type in {
            "call",
            "call_expression",
        }

    # ========================================================
    # Extraction
    # ========================================================

    def _extract_name(
        self,
        node,
        source: bytes,
    ) -> Optional[str]:

        for child in node.children:

            if child.type in {
                "identifier",
                "property_identifier",
                "type_identifier",
            }:

                return self._node_text(
                    child,
                    source,
                )

        return None

    def _extract_call_name(
        self,
        node,
        source: bytes,
    ) -> Optional[str]:

        if not node.children:
            return None

        first = node.children[0]

        return self._node_text(
            first,
            source,
        )

    def _node_text(
        self,
        node,
        source: bytes,
    ) -> str:

        return source[
            node.start_byte:node.end_byte
        ].decode(
            "utf-8",
            errors="replace",
        )

    # ========================================================
    # Language detection
    # ========================================================

    def detect_language(
        self,
        file_path: str,
    ) -> Optional[str]:

        suffix = Path(
            file_path
        ).suffix.lower()

        mapping = {
            ".py": "python",

            ".js": "javascript",
            ".jsx": "javascript",

            ".ts": "typescript",
            ".tsx": "typescript",
        }

        return mapping.get(
            suffix
        )