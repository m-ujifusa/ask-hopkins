"""Advanced chunking strategies for different document types."""
import re
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional, Tuple
from enum import Enum

import nltk
from nltk.tokenize import sent_tokenize

try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

logger = logging.getLogger(__name__)


@dataclass
class ChunkConfig:
    """Configuration for chunking behavior."""
    target_chunk_size: int = 1000  # Target size in characters
    min_chunk_size: int = 200      # Minimum viable chunk
    max_chunk_size: int = 2000     # Maximum chunk size
    overlap_size: int = 200        # Overlap between chunks


class ChunkingStrategy(ABC):
    """Base class for chunking strategies."""

    @abstractmethod
    def chunk(self, text: str, config: ChunkConfig) -> List[str]:
        """Split text into chunks."""
        pass


class RecursiveChunker(ChunkingStrategy):
    """
    Recursive chunking that respects document hierarchy.

    Splits by decreasing levels of semantic importance:
    1. Double newlines (paragraphs/sections)
    2. Single newlines
    3. Sentences
    4. Words (last resort)
    """

    SEPARATORS = [
        "\n\n\n",      # Major section breaks
        "\n\n",        # Paragraph breaks
        "\n",          # Line breaks
        ". ",          # Sentence boundaries
        "? ",
        "! ",
        "; ",
        ", ",          # Clause boundaries
        " ",           # Word boundaries
    ]

    def chunk(self, text: str, config: ChunkConfig) -> List[str]:
        """Recursively split text using hierarchical separators."""
        return self._split_recursive(text, self.SEPARATORS, config)

    def _split_recursive(
        self,
        text: str,
        separators: List[str],
        config: ChunkConfig
    ) -> List[str]:
        """Recursively split text, trying each separator in order."""
        if len(text) <= config.max_chunk_size:
            return [text.strip()] if text.strip() else []

        if not separators:
            # Last resort: hard split
            return self._hard_split(text, config)

        separator = separators[0]
        remaining_separators = separators[1:]

        splits = text.split(separator)

        # If separator didn't help, try next one
        if len(splits) == 1:
            return self._split_recursive(text, remaining_separators, config)

        chunks = []
        current_chunk = ""

        for split in splits:
            # Try adding to current chunk
            potential = current_chunk + separator + split if current_chunk else split

            if len(potential) <= config.target_chunk_size:
                current_chunk = potential
            elif len(current_chunk) >= config.min_chunk_size:
                # Save current chunk and start new one
                chunks.append(current_chunk.strip())
                current_chunk = split
            else:
                # Current chunk too small, split the addition
                if current_chunk:
                    combined = current_chunk + separator + split
                    sub_chunks = self._split_recursive(
                        combined, remaining_separators, config
                    )
                    chunks.extend(sub_chunks[:-1])
                    current_chunk = sub_chunks[-1] if sub_chunks else ""
                else:
                    sub_chunks = self._split_recursive(
                        split, remaining_separators, config
                    )
                    chunks.extend(sub_chunks[:-1])
                    current_chunk = sub_chunks[-1] if sub_chunks else ""

        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        return [c for c in chunks if len(c) >= config.min_chunk_size]

    def _hard_split(self, text: str, config: ChunkConfig) -> List[str]:
        """Hard split when no separators work."""
        chunks = []
        for i in range(0, len(text), config.target_chunk_size):
            chunk = text[i:i + config.target_chunk_size]
            if chunk.strip():
                chunks.append(chunk.strip())
        return chunks


class TranscriptChunker(ChunkingStrategy):
    """
    Specialized chunker for meeting transcripts.

    Keeps speaker turns together and groups related exchanges.
    """

    # Common patterns for speaker identification
    SPEAKER_PATTERNS = [
        r'^([A-Z][A-Za-z\s\.]+):\s*',           # "John Smith: "
        r'^\[([^\]]+)\]\s*',                     # "[Speaker Name]"
        r'^([A-Z]+):\s*',                        # "CHAIRMAN:"
        r'^(Speaker\s*\d+):\s*',                 # "Speaker 1:"
        r'^([A-Za-z]+\s[A-Za-z]+)\s*[-–]\s*',   # "John Smith - "
    ]

    def __init__(self):
        self.speaker_regex = re.compile(
            '|'.join(f'({p})' for p in self.SPEAKER_PATTERNS),
            re.MULTILINE
        )

    def chunk(self, text: str, config: ChunkConfig) -> List[str]:
        """Chunk transcript while preserving speaker turns."""
        # Split into speaker turns
        turns = self._extract_speaker_turns(text)

        if not turns:
            # Fall back to recursive chunking if no speakers detected
            return RecursiveChunker().chunk(text, config)

        # Group turns into chunks
        return self._group_turns(turns, config)

    def _extract_speaker_turns(self, text: str) -> List[Tuple[str, str]]:
        """Extract (speaker, content) tuples from transcript."""
        turns = []
        lines = text.split('\n')

        current_speaker = None
        current_content = []

        for line in lines:
            # Check if line starts with speaker
            speaker_match = None
            for pattern in self.SPEAKER_PATTERNS:
                match = re.match(pattern, line)
                if match:
                    speaker_match = match
                    break

            if speaker_match:
                # Save previous turn
                if current_speaker and current_content:
                    turns.append((
                        current_speaker,
                        ' '.join(current_content).strip()
                    ))

                # Start new turn
                current_speaker = speaker_match.group(1).strip()
                remaining = line[speaker_match.end():].strip()
                current_content = [remaining] if remaining else []
            else:
                # Continue current turn
                if line.strip():
                    current_content.append(line.strip())

        # Don't forget last turn
        if current_speaker and current_content:
            turns.append((current_speaker, ' '.join(current_content).strip()))

        return turns

    def _group_turns(
        self,
        turns: List[Tuple[str, str]],
        config: ChunkConfig
    ) -> List[str]:
        """Group speaker turns into appropriately sized chunks."""
        chunks = []
        current_chunk_parts = []
        current_size = 0

        for speaker, content in turns:
            turn_text = f"{speaker}: {content}"
            turn_size = len(turn_text)

            # If single turn exceeds max, split it
            if turn_size > config.max_chunk_size:
                # Save current chunk first
                if current_chunk_parts:
                    chunks.append('\n\n'.join(current_chunk_parts))
                    current_chunk_parts = []
                    current_size = 0

                # Split the long turn
                sentences = sent_tokenize(content)
                sub_content = []
                sub_size = len(speaker) + 2  # "Speaker: "

                for sentence in sentences:
                    if sub_size + len(sentence) > config.target_chunk_size and sub_content:
                        chunks.append(f"{speaker}: {' '.join(sub_content)}")
                        sub_content = [sentence]
                        sub_size = len(speaker) + 2 + len(sentence)
                    else:
                        sub_content.append(sentence)
                        sub_size += len(sentence) + 1

                if sub_content:
                    current_chunk_parts = [f"{speaker}: {' '.join(sub_content)}"]
                    current_size = sub_size
                continue

            # Check if adding this turn exceeds target
            if current_size + turn_size > config.target_chunk_size and current_chunk_parts:
                chunks.append('\n\n'.join(current_chunk_parts))
                current_chunk_parts = [turn_text]
                current_size = turn_size
            else:
                current_chunk_parts.append(turn_text)
                current_size += turn_size + 2  # Account for \n\n

        # Don't forget last chunk
        if current_chunk_parts:
            chunks.append('\n\n'.join(current_chunk_parts))

        return [c for c in chunks if len(c) >= config.min_chunk_size]


class SemanticSectionChunker(ChunkingStrategy):
    """
    Chunks documents by detecting semantic sections.

    Looks for structural markers like:
    - Headers (ALL CAPS, numbered sections)
    - Agenda items
    - Topic transitions
    """

    SECTION_PATTERNS = [
        r'^#{1,6}\s+.+$',                        # Markdown headers
        r'^[A-Z][A-Z\s]{10,}$',                  # ALL CAPS headers
        r'^\d+\.\s+[A-Z]',                       # "1. Section Title"
        r'^[IVXLC]+\.\s+',                       # "IV. Roman numeral"
        r'^[A-Z]\.\s+',                          # "A. Letter sections"
        r'^(ARTICLE|SECTION|CHAPTER)\s+\d+',    # Legal sections
        r'^(Item|Agenda Item)\s*\d+',            # Agenda items
        r'^\*{3,}$',                             # Dividers
        r'^-{3,}$',
        r'^={3,}$',
    ]

    def __init__(self):
        self.section_regex = re.compile(
            '|'.join(f'({p})' for p in self.SECTION_PATTERNS),
            re.MULTILINE
        )

    def chunk(self, text: str, config: ChunkConfig) -> List[str]:
        """Chunk by semantic sections, then subdivide if needed."""
        sections = self._split_into_sections(text)

        chunks = []
        for section_title, section_content in sections:
            # Prepend title to content for context
            full_section = f"{section_title}\n\n{section_content}" if section_title else section_content

            if len(full_section) <= config.max_chunk_size:
                if len(full_section) >= config.min_chunk_size:
                    chunks.append(full_section.strip())
            else:
                # Subdivide large sections
                sub_chunks = RecursiveChunker().chunk(full_section, config)

                # Add section context to each sub-chunk
                for i, sub_chunk in enumerate(sub_chunks):
                    if section_title and i > 0:
                        # Add abbreviated context
                        contextualized = f"[Continued from: {section_title[:50]}...]\n\n{sub_chunk}"
                        chunks.append(contextualized)
                    else:
                        chunks.append(sub_chunk)

        return chunks

    def _split_into_sections(self, text: str) -> List[Tuple[Optional[str], str]]:
        """Split text into (title, content) tuples."""
        lines = text.split('\n')
        sections = []

        current_title = None
        current_content = []

        for line in lines:
            is_header = bool(self.section_regex.match(line.strip()))

            if is_header:
                # Save previous section
                if current_content:
                    sections.append((
                        current_title,
                        '\n'.join(current_content).strip()
                    ))

                current_title = line.strip()
                current_content = []
            else:
                current_content.append(line)

        # Don't forget last section
        if current_content:
            sections.append((current_title, '\n'.join(current_content).strip()))

        return [(t, c) for t, c in sections if c]  # Filter empty sections


class PDFAwareChunker(ChunkingStrategy):
    """
    Chunker optimized for PDF-extracted text.

    Handles common PDF extraction issues:
    - Hyphenated words across lines
    - Header/footer removal
    - Column detection
    - Table-like structures
    """

    def __init__(self):
        self.semantic_chunker = SemanticSectionChunker()
        self.recursive_chunker = RecursiveChunker()

    def chunk(self, text: str, config: ChunkConfig) -> List[str]:
        """Clean and chunk PDF text."""
        # Step 1: Clean PDF artifacts
        cleaned = self._clean_pdf_text(text)

        # Step 2: Try semantic sectioning first
        chunks = self.semantic_chunker.chunk(cleaned, config)

        # Step 3: If no sections found, use recursive
        if len(chunks) <= 1 and len(cleaned) > config.max_chunk_size:
            chunks = self.recursive_chunker.chunk(cleaned, config)

        return chunks

    def _clean_pdf_text(self, text: str) -> str:
        """Clean common PDF extraction artifacts with Hopkins-specific patterns."""
        # Fix hyphenated words across lines
        text = re.sub(r'(\w+)-\n(\w+)', r'\1\2', text)

        # Remove Hopkins-specific headers/footers (HIGH PRIORITY)
        # Pattern: "Cultivate Hopkins | Appendix B1: Land Use     2"
        text = re.sub(r'Cultivate Hopkins \| Appendix [A-Z]\d+: .+?\s+\d+\s*\n', '\n', text)
        text = re.sub(r'Cultivate Hopkins \| Built Environment\s+\d+\s*\n', '\n', text)
        text = re.sub(r'Cultivate Hopkins \| .+?\s+\d+\s*\n', '\n', text)

        # Remove "CITY OF HOPKINS" headers (common in council documents)
        text = re.sub(r'\n\s*CITY\s*OF\s*HOPKINS\s*\n', '\n', text)

        # Remove standalone page numbers and "Page X" patterns
        text = re.sub(r'\n\s*\d+\s*\n', '\n', text)
        text = re.sub(r'\n\s*Page\s+\d+\s*(of\s+\d+)?\s*\n', '\n', text, flags=re.IGNORECASE)

        # Remove "APPROVED MM/DD/YY" lines
        text = re.sub(r'\n\s*APPROVED\s+\d{1,2}/\d{1,2}/\d{2,4}\s*\n', '\n', text)

        # Remove excessive whitespace but preserve paragraph breaks
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{4,}', '\n\n\n', text)

        # Enhanced position-aware header/footer detection
        lines = text.split('\n')
        if len(lines) > 10:
            # Track line occurrences with position awareness
            line_data = {}
            for idx, line in enumerate(lines):
                stripped = line.strip()
                if stripped and len(stripped) < 80:  # Reduced from 100 for headers
                    if stripped not in line_data:
                        line_data[stripped] = {'count': 0, 'positions': []}
                    line_data[stripped]['count'] += 1
                    # Track relative position (beginning/end of doc)
                    rel_pos = idx / len(lines)
                    line_data[stripped]['positions'].append(rel_pos)

            # Identify headers/footers by frequency and position consistency
            repeated_lines = set()
            threshold = max(3, len(lines) // 20)

            for line_text, data in line_data.items():
                if data['count'] >= threshold:
                    # Check if positions are consistent (headers/footers)
                    positions = data['positions']
                    if len(positions) > 1:
                        # Calculate position variance
                        avg_pos = sum(positions) / len(positions)
                        # If mostly at top (< 0.2) or bottom (> 0.8), likely header/footer
                        if avg_pos < 0.3 or avg_pos > 0.7:
                            repeated_lines.add(line_text)
                        # Or if positions very consistent (low variance)
                        variance = sum((p - avg_pos) ** 2 for p in positions) / len(positions)
                        if variance < 0.01:  # Very consistent positioning
                            repeated_lines.add(line_text)

            # Remove identified headers/footers
            lines = [l for l in lines if l.strip() not in repeated_lines]
            text = '\n'.join(lines)

        return text.strip()


class ComprehensivePlanChunker(ChunkingStrategy):
    """
    Specialized chunker for Hopkins comprehensive plan documents.

    Handles:
    - Multi-line ALL CAPS headers
    - GOAL/Policy hierarchical structures
    - Bullet list grouping
    - Table detection and preservation
    - Context preservation in subdivisions
    """

    def __init__(self):
        self.pdf_aware = PDFAwareChunker()
        self.recursive = RecursiveChunker()

    def chunk(self, text: str, config: ChunkConfig) -> List[str]:
        """Chunk comprehensive plan document while preserving structure."""
        # Step 1: Clean PDF artifacts
        cleaned = self.pdf_aware._clean_pdf_text(text)

        # Step 2: Detect and consolidate multi-line headers
        cleaned = self._consolidate_multiline_headers(cleaned)

        # Step 3: Split into semantic sections
        sections = self._extract_sections(cleaned)

        # Step 4: Process each section
        chunks = []
        for section_header, section_content in sections:
            section_chunks = self._process_section(
                section_header, section_content, config
            )
            chunks.extend(section_chunks)

        # Filter out chunks that are too small
        return [c for c in chunks if len(c) >= config.min_chunk_size]

    def _consolidate_multiline_headers(self, text: str) -> str:
        """Join multi-line ALL CAPS headers into single lines."""
        lines = text.split('\n')
        consolidated = []
        i = 0

        while i < len(lines):
            line = lines[i].strip()

            # Check if this is an ALL CAPS header
            if line and line.isupper() and len(line) > 8:
                # Look ahead for continuation
                header_parts = [line]
                j = i + 1
                while j < len(lines) and lines[j].strip():
                    next_line = lines[j].strip()
                    # If next line is also ALL CAPS and short, it's a continuation
                    if next_line.isupper() and len(next_line) < 80:
                        header_parts.append(next_line)
                        j += 1
                    else:
                        break

                # Join the header parts
                if len(header_parts) > 1:
                    consolidated.append(' '.join(header_parts))
                    i = j
                else:
                    consolidated.append(line)
                    i += 1
            else:
                consolidated.append(line)
                i += 1

        return '\n'.join(consolidated)

    def _extract_sections(self, text: str) -> List[Tuple[Optional[str], str]]:
        """Extract (header, content) tuples for major sections."""
        lines = text.split('\n')
        sections = []
        current_header = None
        current_content = []

        for line in lines:
            stripped = line.strip()

            # Check if this is a major section header
            is_goal = bool(re.match(r'^GOAL\s+\d+', stripped, re.IGNORECASE))
            is_all_caps = stripped and stripped.isupper() and len(stripped) > 8
            is_numbered_section = bool(re.match(r'^\d+\.\s+[A-Z][A-Z\s]+$', stripped))

            if is_goal or is_all_caps or is_numbered_section:
                # Save previous section
                if current_content:
                    sections.append((current_header, '\n'.join(current_content).strip()))

                current_header = stripped
                current_content = []
            else:
                current_content.append(line)

        # Don't forget last section
        if current_content:
            sections.append((current_header, '\n'.join(current_content).strip()))

        return [(h, c) for h, c in sections if c]

    def _process_section(
        self, header: Optional[str], content: str, config: ChunkConfig
    ) -> List[str]:
        """Process a single section, subdividing if necessary."""
        # Prepend header to content for context
        full_section = f"{header}\n\n{content}" if header else content

        # If section fits in one chunk, return it
        if len(full_section) <= config.max_chunk_size:
            if len(full_section) >= config.min_chunk_size:
                return [full_section.strip()]
            return []

        # Section too large - need to subdivide

        # Check if this is a policy section (has bullets)
        if header and ('goal' in header.lower() or 'polic' in header.lower()):
            return self._chunk_policy_section(header, content, config)

        # Check if content contains tables
        if self._has_table(content):
            return self._chunk_table_section(header, content, config)

        # Default: use recursive chunking with context preservation
        sub_chunks = self.recursive.chunk(full_section, config)

        # Add continuation context to subsequent chunks
        if len(sub_chunks) > 1 and header:
            contextualized = [sub_chunks[0]]
            header_context = f"[Continued from: {header[:60]}...]" if len(header) > 60 else f"[Continued from: {header}]"
            for chunk in sub_chunks[1:]:
                contextualized.append(f"{header_context}\n\n{chunk}")
            return contextualized

        return sub_chunks

    def _chunk_policy_section(
        self, header: str, content: str, config: ChunkConfig
    ) -> List[str]:
        """Chunk policy sections by grouping bullets."""
        lines = content.split('\n')

        # Separate intro paragraph from bullets
        intro_lines = []
        bullet_lines = []
        in_bullets = False

        for line in lines:
            stripped = line.strip()
            if stripped.startswith('•') or stripped.startswith('-') or stripped.startswith('*'):
                in_bullets = True
                bullet_lines.append(line)
            elif in_bullets:
                bullet_lines.append(line)
            else:
                intro_lines.append(line)

        intro = '\n'.join(intro_lines).strip()

        # Group bullets
        chunks = []
        current_chunk_lines = [header, '', intro] if intro else [header, '']
        current_size = len(header) + len(intro) + 4

        for line in bullet_lines:
            line_size = len(line) + 1
            if current_size + line_size > config.target_chunk_size and len(current_chunk_lines) > 3:
                # Save current chunk
                chunks.append('\n'.join(current_chunk_lines).strip())
                # Start new chunk with context
                current_chunk_lines = [f"{header} (cont'd)", '']
                current_size = len(header) + 10

            current_chunk_lines.append(line)
            current_size += line_size

        if len(current_chunk_lines) > 2:
            chunks.append('\n'.join(current_chunk_lines).strip())

        return chunks

    def _has_table(self, text: str) -> bool:
        """Detect if text contains table-like structures."""
        # Look for lines with 4+ consecutive spaces (column separators)
        table_lines = re.findall(r'.+\s{4,}.+', text)
        return len(table_lines) > 2

    def _chunk_table_section(
        self, header: Optional[str], content: str, config: ChunkConfig
    ) -> List[str]:
        """Handle sections containing tables."""
        # For now, try to keep table intact
        # If too large, split at paragraph boundaries before/after table
        full_section = f"{header}\n\n{content}" if header else content

        if len(full_section) <= config.max_chunk_size:
            return [full_section.strip()]

        # Use recursive chunking as fallback
        return self.recursive.chunk(full_section, config)


class CouncilMinutesChunker(ChunkingStrategy):
    """
    Specialized chunker for Hopkins council minutes/staff reports.

    Handles:
    - CityCouncilReport boundaries
    - Metadata sections (To/From/Subject/Date)
    - Action sections (RECOMMENDED ACTION, MOTION TO)
    - Overview and supporting information sections
    - Numbered subsections (2.01, 2.02)
    """

    def __init__(self):
        self.pdf_aware = PDFAwareChunker()
        self.recursive = RecursiveChunker()

    def chunk(self, text: str, config: ChunkConfig) -> List[str]:
        """Chunk council minutes while preserving report structure."""
        # Step 1: Clean PDF artifacts
        cleaned = self.pdf_aware._clean_pdf_text(text)

        # Step 2: Split into individual reports
        reports = self._split_reports(cleaned)

        # Step 3: Process each report
        chunks = []
        for report_text in reports:
            report_chunks = self._process_report(report_text, config)
            chunks.extend(report_chunks)

        return [c for c in chunks if len(c) >= config.min_chunk_size]

    def _split_reports(self, text: str) -> List[str]:
        """Split text into individual council reports."""
        # Look for CityCouncilReport pattern
        report_pattern = r'CityCouncilReport\d{4}-\d+'
        matches = list(re.finditer(report_pattern, text))

        if not matches:
            # No report boundaries found, treat as single document
            return [text]

        reports = []
        for i, match in enumerate(matches):
            start = match.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            reports.append(text[start:end].strip())

        return reports

    def _process_report(self, report_text: str, config: ChunkConfig) -> List[str]:
        """Process a single council report."""
        chunks = []

        # Extract metadata and action section (keep together)
        metadata_action = self._extract_metadata_action(report_text)
        if metadata_action and len(metadata_action) >= config.min_chunk_size:
            chunks.append(metadata_action)

        # Extract and chunk overview section
        overview = self._extract_section(report_text, 'OVERVIEW')
        if overview:
            overview_chunks = self._chunk_section('OVERVIEW', overview, config)
            chunks.extend(overview_chunks)

        # Extract and chunk supporting information
        supporting = self._extract_section(report_text, 'SUPPORTING INFORMATION')
        if supporting:
            # Check for numbered subsections
            subsections = self._extract_numbered_subsections(supporting)
            if subsections:
                for subsec_title, subsec_content in subsections:
                    full_subsec = f"{subsec_title}\n{subsec_content}"
                    if len(full_subsec) <= config.max_chunk_size:
                        chunks.append(full_subsec.strip())
                    else:
                        # Split large subsection
                        sub_chunks = self.recursive.chunk(full_subsec, config)
                        chunks.extend(sub_chunks)
            else:
                # No numbered subsections, chunk normally
                supporting_chunks = self._chunk_section(
                    'SUPPORTING INFORMATION', supporting, config
                )
                chunks.extend(supporting_chunks)

        return chunks

    def _extract_metadata_action(self, report_text: str) -> Optional[str]:
        """Extract report metadata and recommended action."""
        lines = report_text.split('\n')
        metadata_lines = []

        # Extract until we hit OVERVIEW or other major section
        for line in lines:
            stripped = line.strip()
            if stripped.startswith(('OVERVIEW', 'SUPPORTING')):
                break
            metadata_lines.append(line)

        return '\n'.join(metadata_lines).strip() if metadata_lines else None

    def _extract_section(self, text: str, section_name: str) -> Optional[str]:
        """Extract a specific section by name."""
        pattern = rf'{section_name}\s*\n'
        match = re.search(pattern, text, re.IGNORECASE)

        if not match:
            return None

        start = match.end()

        # Find next major section or end of text
        next_sections = ['OVERVIEW', 'SUPPORTING INFORMATION', 'RECOMMENDED ACTION']
        next_sections.remove(section_name) if section_name in next_sections else None

        end = len(text)
        for next_sec in next_sections:
            next_match = re.search(rf'{next_sec}\s*\n', text[start:], re.IGNORECASE)
            if next_match:
                end = start + next_match.start()
                break

        return text[start:end].strip()

    def _extract_numbered_subsections(self, text: str) -> List[Tuple[str, str]]:
        """Extract numbered subsections like 2.01, 2.02."""
        # Pattern: "2.01SourceofFunds" or "2.01 Source of Funds"
        pattern = r'(\d+\.\d+[A-Za-z][A-Za-z\s]*?)(?=\d+\.\d+|$)'
        matches = list(re.finditer(pattern, text, re.DOTALL))

        if not matches:
            return []

        subsections = []
        for match in matches:
            title_and_content = match.group(1).strip()
            # Split title from content (title is first line)
            lines = title_and_content.split('\n', 1)
            title = lines[0].strip()
            content = lines[1].strip() if len(lines) > 1 else ''
            if content:
                subsections.append((title, content))

        return subsections

    def _chunk_section(
        self, section_name: str, content: str, config: ChunkConfig
    ) -> List[str]:
        """Chunk a section, adding section name to each chunk."""
        full_text = f"{section_name}\n\n{content}"

        if len(full_text) <= config.max_chunk_size:
            return [full_text.strip()]

        # Split using recursive chunker
        sub_chunks = self.recursive.chunk(full_text, config)

        # Add section context to continuation chunks
        if len(sub_chunks) > 1:
            contextualized = [sub_chunks[0]]
            for chunk in sub_chunks[1:]:
                contextualized.append(f"{section_name} (cont'd)\n\n{chunk}")
            return contextualized

        return sub_chunks


class LegalCodeChunker(ChunkingStrategy):
    """
    Specialized chunker for legal codes (municipal ordinances, development codes).

    Preserves legal document structure:
    - Sections (Sec. X-Y.)
    - Chapter/Article/Division hierarchy
    - Subsections (a), (b), (c)
    - Legal citations and cross-references
    """

    def __init__(self):
        self.recursive = RecursiveChunker()

    def chunk(self, text: str, config: ChunkConfig) -> List[str]:
        """Chunk legal document into semantically coherent pieces."""
        # Clean headers/footers first
        text = self._clean_legal_headers(text)

        # Extract sections with metadata
        sections = self._extract_sections(text)

        # Create chunks from sections
        chunks = []
        for section in sections:
            if len(section['text']) <= config.max_chunk_size:
                # Section fits in one chunk
                chunks.append(section['text'])
            else:
                # Split long section at subsection boundaries
                chunks.extend(self._split_long_section(section, config))

        # Filter out tiny chunks and merge if needed
        chunks = self._merge_small_chunks(chunks, config)

        # Final pass: ensure no oversized chunks remain using recursive fallback
        final_chunks = []
        for chunk in chunks:
            if len(chunk) <= config.max_chunk_size:
                final_chunks.append(chunk)
            else:
                # Use recursive chunker for any remaining oversized chunks
                sub_chunks = self.recursive.chunk(chunk, config)
                final_chunks.extend(sub_chunks)

        return final_chunks

    def _clean_legal_headers(self, text: str) -> str:
        """Remove legal document headers and footers."""
        lines = text.split('\n')
        cleaned = []

        for line in lines:
            # Remove supplement references: CD8:27 Supp. No. 4
            if re.match(r'^CD\d+:\d+\s+Supp\.\s+No\.\s+\d+\s*$', line.strip()):
                continue

            # Remove section header markers: §8-280 BUILDINGS AND CONSTRUCTION
            if re.match(r'^§\d+-\d+\s+[A-Z\s]+$', line.strip()):
                continue

            # Remove page numbers (simple numeric lines)
            if re.match(r'^\s*\d+\s*$', line.strip()):
                continue

            # Remove "Supp. No. X" lines
            if re.match(r'^\s*Supp\.\s+No\.\s+\d+\s*$', line.strip()):
                continue

            cleaned.append(line)

        return '\n'.join(cleaned)

    def _extract_sections(self, text: str) -> List[dict]:
        """Extract legal sections with metadata."""
        sections = []

        # Pattern: Sec. 10-657. Cannabis business complaints.
        # Captures: full match, chapter, section number, title
        pattern = r'(Sec\.\s+(\d+)-(\d+)\.\s+(.+?))\.'

        matches = list(re.finditer(pattern, text))

        if not matches:
            # No sections found, treat as single chunk
            logger.warning("No legal sections detected, using fallback chunking")
            return [{'text': text, 'metadata': {}}]

        for i, match in enumerate(matches):
            section_header = match.group(1)
            chapter = match.group(2)
            section_num = match.group(3)
            section_title = match.group(4).strip()

            # Content is from after this match to start of next match (or end)
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            content = text[start:end].strip()

            # Combine header and content
            full_text = f"{section_header}.\n\n{content}"

            sections.append({
                'text': full_text,
                'metadata': {
                    'section_reference': f"{chapter}-{section_num}",
                    'chapter': chapter,
                    'section_title': section_title
                }
            })

        return sections

    def _split_long_section(self, section: dict, config: ChunkConfig) -> List[str]:
        """Split long sections at subsection boundaries while preserving context."""
        text = section['text']
        chunks = []

        # Extract section header
        header_match = re.match(r'(Sec\.\s+\d+-\d+\..+?)\n', text)
        if not header_match:
            # Fallback to recursive chunker for unknown format
            return self.recursive.chunk(text, config)

        section_header = header_match.group(1)
        content = text[header_match.end():]

        # Try to split at subsection markers: (a), (b), (c)
        # Pattern matches: \n(a) or \n  (a) at start of line
        subsection_pattern = r'\n\s*(\([a-z]\))'
        subsections = re.split(subsection_pattern, content)

        current_chunk = section_header + "\n\n"

        i = 0
        while i < len(subsections):
            part = subsections[i]

            # Check if adding this part would exceed max size
            if len(current_chunk) + len(part) > config.max_chunk_size and len(current_chunk) > config.min_chunk_size:
                # Save current chunk
                chunks.append(current_chunk.strip())
                # Start new chunk with continuation marker
                current_chunk = f"[Continued from {section_header}]\n\n{part}"
            else:
                current_chunk += part

            i += 1

        # Add final chunk
        if current_chunk.strip() and len(current_chunk.strip()) > config.min_chunk_size:
            chunks.append(current_chunk.strip())

        result = chunks if chunks else [text]

        # Ensure no oversized chunks - use recursive chunker as final fallback
        final_result = []
        for chunk in result:
            if len(chunk) <= config.max_chunk_size:
                final_result.append(chunk)
            else:
                # Recursively split oversized chunks
                final_result.extend(self.recursive.chunk(chunk, config))

        return final_result

    def _simple_split(self, text: str, config: ChunkConfig) -> List[str]:
        """Simple paragraph-based splitting as fallback."""
        paragraphs = text.split('\n\n')
        chunks = []
        current_chunk = ""

        for para in paragraphs:
            if len(current_chunk) + len(para) > config.max_chunk_size and current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = para
            else:
                current_chunk += "\n\n" + para if current_chunk else para

        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        return chunks

    def _merge_small_chunks(self, chunks: List[str], config: ChunkConfig) -> List[str]:
        """Merge chunks that are too small with adjacent chunks."""
        if not chunks:
            return []

        merged = []
        current = chunks[0]

        for i in range(1, len(chunks)):
            next_chunk = chunks[i]

            # If current chunk is too small and can fit with next
            if len(current) < config.min_chunk_size and len(current) + len(next_chunk) <= config.max_chunk_size:
                current += "\n\n" + next_chunk
            else:
                merged.append(current)
                current = next_chunk

        # Add the last chunk
        merged.append(current)

        return merged


class DevelopmentCodeChunker(ChunkingStrategy):
    """
    Specialized chunker for Hopkins Development Code documents.

    Handles the specific format of development/zoning codes:
    - Section format: 102-XXX (e.g., 102-210, 102-220)
    - Subsection format: 102-XXX (A), (B), (a), (b)
    - Article headers and zone tables
    - Building type regulations with diagrams
    - Preserves zone context (N1, N2-A, M1, etc.)
    """

    # Hopkins zone codes for context extraction
    ZONE_PATTERNS = [
        r'\b(N1|N2-A|N2-B|N3-A|N3-B)\b',  # Neighborhood zones
        r'\b(NX1|NX2|NX3)\b',               # Neighborhood Mixed-Use
        r'\b(MX1|MX2|MX3|MX4)\b',           # Mixed-Use zones
        r'\b(I1|I2)\b',                      # Industrial zones
        r'\b(P1|P2)\b',                      # Public/Institutional
    ]

    def __init__(self):
        self.recursive = RecursiveChunker()

    # Article name mapping for clean context
    ARTICLE_NAMES = {
        '1': 'Introductory Provisions',
        '2': 'Neighborhood Zones',
        '3': 'Mixed-Use Zones',
        '4': 'Special Purpose Zones',
        '5': 'Principal Uses',
        '6': 'Accessory Uses & Structures',
        '7': 'Building Design',
        '8': 'Landscape & Site Design',
        '9': 'Parking & Mobility',
        '10': 'Signs',
        '11': 'Subdivision Design',
        '12': 'Stormwater & Flood Protection',
        '13': 'Procedures',
        '14': 'Administration',
        '15': 'Nonconformities',
        '16': 'Definitions & Measurements',
    }

    def chunk(self, text: str, config: ChunkConfig) -> List[str]:
        """Chunk development code while preserving section structure and zone context."""
        # Step 1: Clean headers/footers
        cleaned = self._clean_dev_code_text(text)

        # Step 2: Extract sections by 102-XXX pattern
        sections = self._extract_sections(cleaned)

        # Step 3: Process each section with zone context
        chunks = []
        current_article = None

        for section in sections:
            # Track current article based on section ID (102-2XX = Article 2, etc.)
            section_id = section.get('section_id', '')
            if section_id.startswith('102-'):
                # Extract article number from section ID
                # 102-210 -> Article 2, 102-310 -> Article 3, 102-1620 -> Article 16
                section_num = section_id[4:]  # Remove "102-"
                if len(section_num) >= 2:
                    if section_num.startswith('16'):
                        article_num = '16'
                    elif section_num.startswith('15'):
                        article_num = '15'
                    elif section_num.startswith('14'):
                        article_num = '14'
                    elif section_num.startswith('13'):
                        article_num = '13'
                    elif section_num.startswith('12'):
                        article_num = '12'
                    elif section_num.startswith('11'):
                        article_num = '11'
                    elif section_num.startswith('10'):
                        article_num = '10'
                    else:
                        article_num = section_num[0]  # First digit

                    article_name = self.ARTICLE_NAMES.get(article_num, '')
                    if article_name:
                        current_article = f"Article {article_num}: {article_name}"

            # Add article context to section metadata
            section['article'] = current_article

            # Extract zone context from section content
            zones = self._extract_zone_context(section['text'])
            section['zones'] = zones

            # Process section into chunks
            section_chunks = self._process_section(section, config)
            chunks.extend(section_chunks)

        # Filter and merge small chunks
        chunks = self._merge_small_chunks(chunks, config)

        return [c for c in chunks if len(c) >= config.min_chunk_size]

    def _clean_dev_code_text(self, text: str) -> str:
        """Clean Hopkins Development Code specific artifacts."""
        lines = text.split('\n')
        cleaned_lines = []

        for line in lines:
            stripped = line.strip()

            # Remove page headers like "Development Code CITY OF HOPKINS MN Article 2..."
            if re.match(r'^Development Code\s+CITY OF HOPKINS', stripped):
                continue

            # Remove page footers like "CITY OF HOPKINS MN Effective July 28, 2022"
            if re.match(r'^CITY OF HOPKINS MN\s+Effective', stripped):
                continue

            # Remove standalone page numbers like "2-2", "3-15", "10-1"
            if re.match(r'^\d+-\d+$', stripped):
                continue

            # Remove "Chapter 102 | Development Code" headers
            if re.match(r'^Chapter\s+\d+\s*\|\s*Development Code', stripped):
                continue

            # Remove Roman numeral page markers
            if re.match(r'^[ivxlc]+$', stripped.lower()) and len(stripped) < 6:
                continue

            cleaned_lines.append(line)

        text = '\n'.join(cleaned_lines)

        # Fix hyphenated words across lines
        text = re.sub(r'(\w+)-\n(\w+)', r'\1\2', text)

        # Reduce excessive whitespace
        text = re.sub(r'\n{4,}', '\n\n\n', text)

        return text.strip()

    def _extract_sections(self, text: str) -> List[dict]:
        """Extract sections based on 102-XXX pattern."""
        sections = []

        # Pattern: 102-XXX at start of line (main sections)
        # Matches: 102-210, 102-220, 102-3100, etc.
        section_pattern = r'^(102-\d+)\s+'

        lines = text.split('\n')
        current_section = None
        current_lines = []
        current_section_id = None

        for line in lines:
            match = re.match(section_pattern, line.strip())

            if match:
                # Save previous section
                if current_section_id and current_lines:
                    sections.append({
                        'section_id': current_section_id,
                        'text': '\n'.join(current_lines).strip()
                    })

                # Start new section
                current_section_id = match.group(1)
                current_lines = [line]
            else:
                current_lines.append(line)

        # Don't forget last section
        if current_section_id and current_lines:
            sections.append({
                'section_id': current_section_id,
                'text': '\n'.join(current_lines).strip()
            })

        # If no sections found, treat as single block
        if not sections:
            sections = [{'section_id': 'unknown', 'text': text}]

        return sections

    def _extract_zone_context(self, text: str) -> List[str]:
        """Extract zone codes mentioned in the text."""
        zones = set()
        for pattern in self.ZONE_PATTERNS:
            matches = re.findall(pattern, text)
            zones.update(matches)
        return sorted(list(zones))

    def _process_section(self, section: dict, config: ChunkConfig) -> List[str]:
        """Process a single section into chunks."""
        text = section['text']
        section_id = section['section_id']
        article = section.get('article', '')
        zones = section.get('zones', [])

        # Build context prefix
        context_parts = []
        if article:
            context_parts.append(article)
        if zones:
            context_parts.append(f"Zones: {', '.join(zones)}")

        context_prefix = f"[{' | '.join(context_parts)}]\n\n" if context_parts else ""

        full_text = context_prefix + text

        # If section fits in one chunk, return it
        if len(full_text) <= config.max_chunk_size:
            return [full_text.strip()]

        # Section too large - split at subsection boundaries
        chunks = self._split_at_subsections(section_id, text, context_prefix, config)

        # Ensure no chunk exceeds max size (use recursive as fallback)
        final_chunks = []
        for chunk in chunks:
            if len(chunk) <= config.max_chunk_size:
                final_chunks.append(chunk)
            else:
                # Split oversized chunks using recursive chunker
                sub_chunks = self.recursive.chunk(chunk, config)
                final_chunks.extend(sub_chunks)

        return final_chunks

    def _split_at_subsections(
        self,
        section_id: str,
        text: str,
        context_prefix: str,
        config: ChunkConfig
    ) -> List[str]:
        """Split large sections at subsection boundaries (A), (B), etc."""
        chunks = []

        # Pattern for subsections: 102-XXX (A), 102-XXX (B), etc.
        subsection_pattern = rf'({re.escape(section_id)}\s*\([A-Z]\))'

        parts = re.split(subsection_pattern, text)

        current_chunk = context_prefix
        current_subsection = None

        i = 0
        while i < len(parts):
            part = parts[i]

            # Check if this is a subsection header
            if re.match(rf'{re.escape(section_id)}\s*\([A-Z]\)', part.strip()):
                current_subsection = part.strip()
                i += 1
                # Get content after subsection header
                if i < len(parts):
                    content = parts[i]
                    subsection_text = f"{current_subsection}\n{content}"
                else:
                    subsection_text = current_subsection
            else:
                subsection_text = part

            # Check if adding this would exceed max size
            if len(current_chunk) + len(subsection_text) > config.max_chunk_size:
                if len(current_chunk.strip()) >= config.min_chunk_size:
                    chunks.append(current_chunk.strip())

                # Start new chunk with continuation context
                if current_subsection:
                    current_chunk = f"{context_prefix}[Continued from {section_id}]\n\n{subsection_text}"
                else:
                    current_chunk = f"{context_prefix}{subsection_text}"
            else:
                current_chunk += subsection_text

            i += 1

        # Add final chunk
        if current_chunk.strip() and len(current_chunk.strip()) >= config.min_chunk_size:
            chunks.append(current_chunk.strip())

        # If splitting didn't work well, fall back to recursive
        if not chunks:
            return self.recursive.chunk(context_prefix + text, config)

        return chunks

    def _merge_small_chunks(self, chunks: List[str], config: ChunkConfig) -> List[str]:
        """Merge chunks that are too small."""
        if not chunks:
            return []

        merged = []
        current = chunks[0]

        for i in range(1, len(chunks)):
            next_chunk = chunks[i]

            # If current is small and can merge with next
            if len(current) < config.min_chunk_size * 1.5 and \
               len(current) + len(next_chunk) <= config.max_chunk_size:
                current += "\n\n" + next_chunk
            else:
                if len(current) >= config.min_chunk_size:
                    merged.append(current)
                current = next_chunk

        if len(current) >= config.min_chunk_size:
            merged.append(current)

        return merged


class DocumentType(Enum):
    """Document types for automatic chunker selection."""
    COMPREHENSIVE_PLAN = "comprehensive_plan"
    COUNCIL_MINUTES = "council_minutes"
    COUNCIL_TRANSCRIPT = "council_transcript"
    MUNICIPAL_ORDINANCES = "municipal_ordinances"
    DEVELOPMENT_CODE = "development_code"
    PDF = "pdf"
    TRANSCRIPT = "transcript"
    GENERAL = "general"
    STRUCTURED = "structured"  # Documents with clear sections


def detect_document_type(text: str, file_extension: str) -> DocumentType:
    """Detect document type for optimal chunking strategy with Hopkins-specific detection."""
    text_lower = text.lower()

    # Priority 0: Check for Hopkins Development Code FIRST
    # Must be very specific to avoid matching the Code of Ordinances which references it

    # Check for the specific Hopkins Development Code title/header
    # The actual document has "Development Code City of Hopkins" on title page
    # and headers like "Development Code CITY OF HOPKINS MN"
    is_dev_code_document = bool(re.search(
        r'Development\s+Code\s+(City\s+of\s+Hopkins|CITY\s+OF\s+HOPKINS)',
        text
    ))

    # Also check for 102-XXX as actual section headers (not just references)
    # In the dev code, sections appear as "102-210 Neighborhood Zones" at line starts
    dev_code_section_headers = len(re.findall(r'^102-\d{3,4}\s+[A-Z]', text, re.MULTILINE))

    # Check for zone references (N1, N2-A, MX1, etc.) - strong indicator
    zone_references = len(re.findall(r'\b(N[1-3]-?[AB]?|NX[1-3]|MX[1-4]|I[1-2]|P[1-2])\b', text))

    # Strong match: Has the title AND section headers
    if is_dev_code_document and dev_code_section_headers >= 5:
        return DocumentType.DEVELOPMENT_CODE

    # Alternative: Many section headers with zone references (the core content)
    if dev_code_section_headers >= 20 and zone_references >= 10:
        return DocumentType.DEVELOPMENT_CODE

    # Priority 1: Check for Hopkins Comprehensive Plan
    comp_plan_indicators = [
        'cultivate hopkins',
        'appendix b',
    ]
    comp_plan_score = sum(1 for ind in comp_plan_indicators if ind in text_lower)

    # Check for GOAL patterns (strong indicator of comprehensive plan)
    goal_pattern_count = len(re.findall(r'\bGOAL\s+\d+\b', text, re.IGNORECASE))

    if comp_plan_score >= 1 or goal_pattern_count >= 2:
        return DocumentType.COMPREHENSIVE_PLAN

    # Priority 2: Check for Council Minutes (staff reports)
    council_minutes_indicators = [
        'citycouncilreport',
        'recommended action',
        'motion to',
    ]
    council_minutes_score = sum(1 for ind in council_minutes_indicators if ind in text_lower)

    # Check for report metadata patterns
    has_report_metadata = bool(re.search(r'(To|From|Subject|Date):', text))

    if council_minutes_score >= 2 or (council_minutes_score >= 1 and has_report_metadata):
        return DocumentType.COUNCIL_MINUTES

    # Priority 2.5: Check for Municipal Ordinances
    ordinance_indicators = [
        'code of ordinances',
        'ordinance',
        'municipal code',
    ]
    ordinance_score = sum(1 for ind in ordinance_indicators if ind in text_lower)

    # Check for legal section patterns: Sec. 10-657
    legal_section_pattern = len(re.findall(r'Sec\.\s+\d+-\d+\.', text))

    if ordinance_score >= 1 or legal_section_pattern >= 3:
        return DocumentType.MUNICIPAL_ORDINANCES

    # Priority 3: Check for Council Transcript (meeting transcripts with speakers)
    transcript_indicators = [
        'meeting transcript',
        'proceedings',
        'public comment',
    ]
    if any(ind in text_lower for ind in transcript_indicators):
        # Count speaker patterns to confirm
        speaker_line_count = len(re.findall(r'^[A-Z][A-Za-z\s\.]+:\s*\S', text, re.MULTILINE))
        if speaker_line_count > 5:
            return DocumentType.COUNCIL_TRANSCRIPT

    # Check file extension and fallback patterns
    if file_extension in ['.pdf']:
        # General transcript indicators (for non-council transcripts)
        speaker_line_count = len(re.findall(r'^[A-Z][A-Za-z\s\.]+:\s*\S', text, re.MULTILINE))
        if speaker_line_count > 5:
            return DocumentType.TRANSCRIPT
        return DocumentType.PDF

    # Structured document indicators
    section_patterns = [
        r'^#{1,6}\s+',
        r'^\d+\.\s+[A-Z]',
        r'^[IVXLC]+\.\s+',
        r'^ARTICLE\s+',
        r'^SECTION\s+',
    ]
    section_count = sum(
        len(re.findall(p, text, re.MULTILINE))
        for p in section_patterns
    )
    if section_count > 3:
        return DocumentType.STRUCTURED

    return DocumentType.GENERAL


def get_chunker_for_type(doc_type: DocumentType) -> ChunkingStrategy:
    """Get appropriate chunker for document type with Hopkins-specific chunkers."""
    chunkers = {
        DocumentType.COMPREHENSIVE_PLAN: ComprehensivePlanChunker(),
        DocumentType.COUNCIL_MINUTES: CouncilMinutesChunker(),
        DocumentType.COUNCIL_TRANSCRIPT: TranscriptChunker(),
        DocumentType.MUNICIPAL_ORDINANCES: LegalCodeChunker(),
        DocumentType.DEVELOPMENT_CODE: DevelopmentCodeChunker(),
        DocumentType.PDF: PDFAwareChunker(),
        DocumentType.TRANSCRIPT: TranscriptChunker(),
        DocumentType.STRUCTURED: SemanticSectionChunker(),
        DocumentType.GENERAL: RecursiveChunker(),
    }
    return chunkers.get(doc_type, RecursiveChunker())


def smart_chunk(
    text: str,
    file_extension: str = "",
    config: Optional[ChunkConfig] = None
) -> List[str]:
    """
    Intelligently chunk text based on detected document type.

    Args:
        text: Document text to chunk
        file_extension: File extension hint (e.g., '.pdf')
        config: Optional chunking configuration

    Returns:
        List of text chunks
    """
    if config is None:
        config = ChunkConfig()

    doc_type = detect_document_type(text, file_extension)
    logger.info(f"Detected document type: {doc_type.value}")

    chunker = get_chunker_for_type(doc_type)
    chunks = chunker.chunk(text, config)

    logger.info(f"Created {len(chunks)} chunks using {chunker.__class__.__name__}")

    return chunks
