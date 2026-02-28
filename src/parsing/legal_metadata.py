"""
Legal document metadata extraction.

Extracts legal-specific metadata like case numbers, courts, parties, etc.
Ported from legal_digital_factory MetadataExtractor.
"""

import re
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
from collections import Counter


class LegalMetadataExtractor:
    """
    Extract metadata from legal documents.

    Extracts:
    - Case numbers (案号)
    - Court names (法院名称)
    - Parties (原告/被告)
    - Filing dates (立案日期)
    - Claim amounts (标的额)
    - Document classification (L1-L4 taxonomy)
    """

    # Case number patterns
    CASE_NUMBER_PATTERNS = [
        r'[(（](\d{4})[)）]\s*([\w\u4e00-\u9fff]+)\s*\D*\s*(\d+)\s*号',
        r'(\d{4})年\s*([\w\u4e00-\u9fff]+)\s*(\d+)\s*号',
    ]

    # L1 Categories (Domain)
    L1_CATEGORIES = {
        '公司合规': ['公司', '合规', '治理', '章程', '股东', '股权', '董事会'],
        '破产实务': ['破产', '重整', '清算', '债权', '债务人', '债权人会议'],
        '民商事诉讼': ['诉讼', '仲裁', '合同', '侵权', '担保', '判决', '原告', '被告'],
        '执行保全': ['执行', '保全', '查封', '扣押', '冻结', '执行异议'],
        '家事债务': ['家事', '婚姻', '继承', '债务', '离婚', '抚养', '赡养'],
    }

    # L2 Categories (Type)
    L2_CATEGORIES = {
        '法理研究': ['法理', '理论', '研究', '学术', '学说'],
        '实务SOP': ['实务', 'SOP', '流程', '操作', '指引', '标准化', '规程'],
        '典型案例': ['案例', '典型', '判例', '实例', '案例研究'],
        '专家讲座': ['讲座', '专家', '培训', '授课', '研讨会', 'presentation'],
        '法律法规': ['法律', '法规', '规定', '条例', '司法解释'],
    }

    # Source type mapping
    SOURCE_TYPES = {
        '.pdf': 'scanned_document',
        '.docx': 'digital_document',
        '.doc': 'digital_document',
        '.txt': 'digital_document',
        '.md': 'digital_document',
        '.pptx': 'digital_document',
        '.ppt': 'digital_document',
    }

    def __init__(self):
        self._jieba_available = self._check_jieba()

    def _check_jieba(self) -> bool:
        """Check if jieba is available for Chinese word segmentation."""
        try:
            import jieba
            return True
        except ImportError:
            return False

    def extract(self, content: str, file_path: Path) -> Dict[str, Any]:
        """
        Extract complete metadata from legal document.

        Args:
            content: Document text content
            file_path: Original file path

        Returns:
            Dictionary with extracted metadata
        """
        metadata = {
            'asset_id': self._generate_asset_id(file_path),
            'file_name': file_path.name,
            'created_date': datetime.now().isoformat(),
            'file_size': file_path.stat().st_size,
        }

        # Classification (L1, L2)
        classification = self._classify(content)
        metadata.update(classification)

        # Entity extraction
        entities = self._extract_entities(content)
        metadata.update(entities)

        # Summary and keywords
        metadata['summary'] = self._extract_summary(content)
        metadata['keywords'] = self._extract_keywords(content)

        # Source type (L3, L4)
        suffix = file_path.suffix.lower()
        metadata['L3_source_type'] = self.SOURCE_TYPES.get(suffix, 'unknown')
        metadata['L4_specific'] = suffix.lstrip('.')

        return metadata

    def _classify(self, content: str) -> Dict[str, Any]:
        """Classify document into L1 and L2 categories."""
        content_lower = content.lower()

        # L1 classification
        l1_scores = {}
        for cat, keywords in self.L1_CATEGORIES.items():
            score = sum(1 for kw in keywords if kw in content_lower)
            l1_scores[cat] = score / len(keywords) if keywords else 0

        best_l1 = max(l1_scores.items(), key=lambda x: x[1])
        l1_category = best_l1[0] if best_l1[1] > 0 else '民商事诉讼'

        # L2 classification
        l2_scores = {}
        for cat, keywords in self.L2_CATEGORIES.items():
            score = sum(1 for kw in keywords if kw in content_lower)
            l2_scores[cat] = score / len(keywords) if keywords else 0

        best_l2 = max(l2_scores.items(), key=lambda x: x[1])
        l2_category = best_l2[0] if best_l2[1] > 0 else '典型案例'

        return {
            'L1_category': l1_category,
            'L2_category': l2_category,
            'classification_confidence': max(best_l1[1], best_l2[1]) if best_l1[1] > 0 or best_l2[1] > 0 else 0.3
        }

    def _extract_entities(self, content: str) -> Dict[str, Any]:
        """Extract legal entities from content."""
        entities = {}

        # Case number (案号)
        for pattern in self.CASE_NUMBER_PATTERNS:
            match = re.search(pattern, content)
            if match:
                entities['case_number'] = ''.join(match.groups())
                break

        # Court name (法院)
        court_match = re.search(r'([^\n。]*人民法院[^\n。]*)', content)
        if court_match:
            entities['court_name'] = court_match.group(1).strip()

        # Dates (日期)
        date_pattern = r'(\d{4})年(\d{1,2})月(\d{1,2})日'
        dates = re.findall(date_pattern, content)
        if dates:
            date_strs = [f'{y}-{int(m):02d}-{int(d):02d}' for y, m, d in dates]
            entities['filing_date'] = min(date_strs)

        # Amount (标的额)
        amount_match = re.search(r'(\d+(?:\.\d+)?)\s*[万元亿元]', content)
        if amount_match:
            entities['claim_amount'] = amount_match.group(1)

        # Parties (当事人)
        if '原告' in content:
            plaintiff_match = re.search(r'原告[:：]?\s*([\u4e00-\u9fff]{2,4})', content)
            if plaintiff_match:
                entities['plaintiff'] = plaintiff_match.group(1)

        if '被告' in content:
            defendant_match = re.search(r'被告[:：]?\s*([\u4e00-\u9fff]{2,4})', content)
            if defendant_match:
                entities['defendant'] = defendant_match.group(1)

        return entities

    def _extract_summary(self, content: str, max_len: int = 500) -> str:
        """Extract document summary from beginning."""
        if not content:
            return ''

        # Take first few sentences
        sentences = re.split(r'[。！？.!?]', content)
        summary = ''
        for sent in sentences[:5]:
            if len(summary) + len(sent) > max_len:
                break
            summary += sent + '。'

        return summary[:max_len]

    def _extract_keywords(self, content: str, max_keywords: int = 10) -> str:
        """Extract keywords using jieba if available."""
        if not content:
            return ''

        if not self._jieba_available:
            # Fallback: use most common words
            words = re.findall(r'[\u4e00-\u9fff]{2,4}', content)
            stop_words = {'原告', '被告', '法院', '本院', '判决', '本院认为'}
            words = [w for w in words if w not in stop_words]
            common = Counter(words).most_common(max_keywords)
            return '，'.join(w for w, _ in common)

        try:
            import jieba

            stop_words = {'的', '了', '在', '是', '有', '和', '与', '或', '但', '而', '对',
                          '原告', '被告', '法院', '本院', '判决', '本院认为'}

            words = [w for w in jieba.cut(content)
                     if len(w) > 1 and w not in stop_words]

            common = Counter(words).most_common(max_keywords)
            return '，'.join(w for w, _ in common)
        except Exception:
            return ''

    def _generate_asset_id(self, file_path: Path) -> str:
        """Generate unique asset ID for file."""
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        hasher = hashlib.sha256()
        hasher.update(file_path.name.encode())
        file_hash = hasher.hexdigest()[:8]
        return f'LDF_{timestamp}_{file_hash}'


class LegalTaxonomy:
    """
    Legal document taxonomy (L1-L4 classification system).

    From legal_digital_factory, provides consistent categorization
    for legal documents.
    """

    LEVELS = {
        'L1': 'Domain (领域)',
        'L2': 'Case Type (案由)',
        'L3': 'Source Type (来源类型)',
        'L4': 'Format (具体格式)'
    }

    @classmethod
    def get_category_path(cls, l1: str, l2: str, l3: str, l4: str) -> str:
        """Build hierarchical category path."""
        return f"{l1}/{l2}/{l3}_{l4}"
