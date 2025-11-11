# Embedding Model Configuration Guide

## Current Model

**Model**: `paraphrase-multilingual-MiniLM-L12-v2`

**Location**: `backend/services/embedding_service.py:158`

**Status**: Hardcoded (not configurable)

```python
model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
```

## Why This Model Was Chosen

### ✅ Advantages

1. **Multilingual Support** (50+ languages)
   - Essential for Grünenthal's global operations
   - Handles English, German, Spanish, French, etc.
   - Cross-lingual semantic search

2. **Good Performance**
   - Fast inference (~1000 sentences/second)
   - Moderate size (~420MB)
   - Efficient for production use

3. **Medical Terminology**
   - Understands medical terms across languages
   - Handles synonyms and related concepts
   - Works well for clinical content

4. **Unified Vector Space**
   - All languages in same 384-dimensional space
   - Enables cross-lingual matching
   - No translation needed

### ⚠️ Limitations

1. **Not Medical-Specific**
   - General-purpose model (not trained on medical data)
   - May miss some medical domain nuances
   - Requirements mention "Clinical BERT" but this is general-purpose

2. **No Configuration Option**
   - Currently hardcoded
   - Cannot switch models without code changes

## Alternative Models

### Option 1: Clinical BERT Models (English Only)

**Models**:
- `emilyalsentzer/Bio_ClinicalBERT` - Clinical BERT trained on medical text
- `dmis-lab/biobert-base-cased-v1.1` - BioBERT for biomedical text

**Pros**:
- ✅ Better medical terminology understanding
- ✅ Trained on clinical/medical data
- ✅ Higher accuracy for medical concepts

**Cons**:
- ❌ English-only (no multilingual support)
- ❌ Cannot handle German, Spanish, etc.
- ❌ Would break FR-018 (Cross-lingual Retrieval)

**Verdict**: ❌ **Not suitable** - Would lose multilingual capability

### Option 2: Multilingual Clinical Models

**Models**:
- `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` - Larger multilingual model
- `intfloat/multilingual-e5-large` - Multilingual E5 model

**Pros**:
- ✅ Multilingual support maintained
- ✅ Better performance than current model
- ✅ Larger models may have better medical understanding

**Cons**:
- ⚠️ Still not specifically medical-trained
- ⚠️ Larger models = slower inference
- ⚠️ More memory required

**Verdict**: ⚠️ **Possible upgrade** - Better performance but still general-purpose

### Option 3: Hybrid Approach (Not Implemented)

**Concept**: Use different models for different languages
- Clinical BERT for English
- Multilingual model for other languages

**Pros**:
- ✅ Best medical accuracy for English
- ✅ Multilingual support maintained

**Cons**:
- ❌ Complex implementation
- ❌ Different vector spaces (cannot compare directly)
- ❌ More complex architecture

**Verdict**: ❌ **Not recommended** - Too complex, loses unified vector space

## Recommendation

### Current Model is Good For:
- ✅ Multilingual medical inquiries (FR-018 requirement)
- ✅ Cross-lingual semantic search
- ✅ Production performance
- ✅ Mixed-language content

### Consider Upgrade If:
- ⚠️ Need better medical terminology accuracy
- ⚠️ Willing to sacrifice multilingual support
- ⚠️ Have resources for larger models

### Best Practice: Make Model Configurable

**Recommendation**: Add configuration option to allow model switching:

```python
# In config.py
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")

# In embedding_service.py
model = SentenceTransformer(config.EMBEDDING_MODEL)
```

This allows:
- Easy model switching via environment variable
- Testing different models
- Production flexibility

## Model Comparison

| Model | Languages | Medical | Speed | Size | Best For |
|-------|-----------|---------|-------|------|----------|
| **Current**: `paraphrase-multilingual-MiniLM-L12-v2` | 50+ | Good | Fast | 420MB | ✅ **Multilingual medical** |
| `Bio_ClinicalBERT` | English | Excellent | Fast | 420MB | English-only medical |
| `paraphrase-multilingual-mpnet-base-v2` | 50+ | Good | Medium | 1.2GB | Better multilingual |
| `multilingual-e5-large` | 100+ | Good | Slow | 2.3GB | Best multilingual |

## Current Implementation

**Code**: `backend/services/embedding_service.py:158`

```python
# Hardcoded model
model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
```

**No Configuration**: Model name is hardcoded, cannot be changed without code modification.

## Making It Configurable

To make the model configurable, add to `config.py`:

```python
# Add to Config class
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
```

Then update `embedding_service.py`:

```python
# Use config instead of hardcoded
model = SentenceTransformer(config.EMBEDDING_MODEL)
```

**Environment Variable**:
```bash
# .env file
EMBEDDING_MODEL=paraphrase-multilingual-MiniLM-L12-v2
# OR
EMBEDDING_MODEL=paraphrase-multilingual-mpnet-base-v2
```

## Summary

**Current Model**: `paraphrase-multilingual-MiniLM-L12-v2`
- ✅ **Best choice** for multilingual medical content
- ✅ Meets FR-018 requirements (cross-lingual retrieval)
- ⚠️ Not medical-specific (but works well)
- ⚠️ Hardcoded (not configurable)

**Recommendation**: 
1. **Keep current model** - It's the best choice for multilingual medical use case
2. **Make it configurable** - Add environment variable for flexibility
3. **Consider upgrade** - Only if multilingual support is not needed

**For Grünenthal's use case** (mixed English/local language content), the current model is **optimal**.

