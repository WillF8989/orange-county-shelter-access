# Publication checklist

**Do not submit a preprint yet.** Finish the model run, quality assurance, and manuscript first.

## Phase A — Run and audit
1. Source data retrieval has been completed in GitHub Actions; archive the source-data artifact for reproducibility.
2. Review `data/processed/shelters_geocoded.csv`: 13 Census-geocoder matches plus one manual Lake Nona High coordinate. Verify all campus pins; do not consider manual coordinate fully validated until pin review is complete.
3. Run the GitHub Actions workflow **Run shelter accessibility model (manual run)** (requires the `CENSUS_API_KEY` secret).
4. Retrieve the `orange-county-accessibility-model-outputs` artifact.
5. Review output tables/maps. Check tract population totals, route monotonicity, FEMA coverage, flood-edge removal, graph connectivity, coordinate snapping, and outliers.
6. Record data retrieval dates, OSM network snapshot/version, ACS/TIGER vintages, and software versions. Do not proceed to manuscript claims until QA is confirmed.

## Phase B — Manuscript
1. Use `manuscript/manuscript_template.md` as the outline.
2. Fill results only from verified outputs.
3. Include operational definitions, citations, methods, limitations, and figure captions.
4. Check every value against CSV output.
5. Export the final manuscript to PDF and keep editable source.

## Phase C — GitHub
1. Review repository and shelter roster/source terms before sharing.
2. Exclude virtual environments, caches, private API keys, and temporary files.
3. Upload processed data/results only after QA.
4. Add repository topics and a description.
5. After results and paper are frozen, tag a release (for example `v1.0.0`) and write clear release notes.

## Phase D — Zenodo DOI
1. Sign in to Zenodo and connect GitHub in integration settings.
2. Enable this repository for archiving.
3. Create a GitHub release after the analysis is frozen.
4. Verify the archive record/files.
5. Publish the Zenodo record to mint the DOI.
6. Add DOI to `CITATION.cff`, README, and manuscript.

## Phase E — OSF Preprints
1. Submit the final manuscript PDF to OSF Preprints, not an unfinished draft.
2. Provide title, abstract, author, keywords, disclosures, and funding/ethics details accurately.
3. Include the GitHub repository and DOI links.
4. Check the preview and follow moderation/screening requirements.
5. Remember that preprints are not peer-reviewed journal publication. Recheck the current preprint server AI-authorship policy and ensure the manuscript is your own writing.

**Recommended sequence:** analysis → QA → manuscript → GitHub release → Zenodo DOI → preprint → stakeholder updates.
