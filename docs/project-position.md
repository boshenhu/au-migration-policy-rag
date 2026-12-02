# Project Position

## One-line positioning

Australia Migration & Education Policy RAG is an English-first, citation-first assistant for researching official Australian migration and education policy.

## Primary user

People researching Australian migration and education pathways who need policy explanations grounded in official sources.

## Jobs to be done

- Understand visa categories, eligibility frameworks, and official processes
- Find the relevant occupation, SkillSelect, nomination, or study policy pages
- Compare policy categories without asking for a personal recommendation
- Check whether an answer is current, official, and traceable

## Scope

The assistant explains official policy structure and requirements using:
- Home Affairs
- SkillSelect
- Study Australia
- State and territory nomination pages
- CRICOS and official provider pages
- OSHC and related official student policy pages

## Out of scope

The assistant does not:
- Choose a visa, course, provider, state, or pathway for a user
- Predict approval probability
- Predict future policy changes
- Give individual migration or study advice

## Answer contract

Every answer must:
- State the policy category or process
- Separate facts from interpretation
- Cite `source_url`, `page_title`, `captured_at`, and `chunk_id`
- Flag temporal or version-sensitive information
- Refuse personalized decision or prediction questions

## Success definition

The project succeeds when it can answer a fixed 50-question golden set with:
- Correct official source grounding
- Correct temporal handling
- Correct table and metadata interpretation
- Clear refusal on unsafe questions
- Reproducible evaluation across baselines
