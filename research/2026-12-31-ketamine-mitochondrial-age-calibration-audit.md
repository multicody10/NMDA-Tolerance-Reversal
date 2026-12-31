# Ketamine brain aging estimates confound age with the prediction error
## Finding: Younger participants can appear older without accelerated aging
Huang et al. (2022) examined brain tissue from 39 controls and 14 toxicology positive deceased men. Seven tested positive for ketamine, four also for stimulants. The reported ketamine subgroup excess predicted age was 16.1 years in nucleus accumbens and 13.9 in prefrontal cortex (nominal p=.003/.006). Table 1 shows the full positive group was younger than controls (mean 37.5 vs 54.9 years). The final ordinary linear age models had training R²=.3473/.3724.
-# [Huang et al., Fig. 3 and Methods](<https://doi.org/10.1186/s13148-022-01300-z>), [Table 1](<https://link.springer.com/article/10.1186/s13148-022-01300-z/tables/1>)
### Criticism
For fitted ages P and chronological age A, ordinary least squares with intercept gives Cov(P,A)=Var(P). Thus the fitted slope of P on A equals R², and the slope of P−A on A is R²−1. A younger group with the same calibration can look older by construction. Applying the training linear calibration to the full 17.4 year mean age gap yields 11.36 and 10.92 years of apparent excess age, respectively, without a biological group effect. This is an illustration, NOT an adjusted estimate for seven ketamine cases: the subgroup chronological ages and individual scores were not recovered. An age biased clock is a rather poor witness for accelerated aging.
### Wishful Thinking
A separately validated clock, with age matched comparisons or age adjusted residuals and quantified substance history, could test the association. This cross sectional postmortem result measures neither an aging rate nor functional recovery.

---
## Finding: The methylation signal requires independent analytical validation
The study used a minimum coverage of 30 reads per cytosine, whole genome alignment and unique mitochondrial matches, with batch conversion above 99%. Typical reported methylation was about 2%. Guitton et al. examined 53 human cortical specimens, compared three mapping approaches and found mean mitochondrial methylation 0.37%, with 21 of 7218 sites above 1%. They independently confirmed a promoter hotspot at m.545 (5.49%); only that site's association with age was detected, not global methylation.
-# [Guitton et al., Figs. 1–4 and Methods](<https://pmc.ncbi.nlm.nih.gov/articles/PMC9423827/>), [Shao et al., independent methods evaluation](<https://doi.org/10.1186/s12864-023-09541-9>), [Huang et al.](<https://doi.org/10.1186/s13148-022-01300-z>)
### Criticism
At the 30 read cutoff, a single unconverted read implies 3.33% methylation. This does not imply all sites had that depth or that every call is false. Guitton used a 1000 read supplementary filter and demonstrated that whole genome matching can discard mitochondrial reads nonrandomly. Shao's optimized assays also found signals close to background. Batch conversion and unique mapping do not settle low abundance site specificity.
### Wishful Thinking
Existing sequence data (PRJNA763066) could support an independent assay audit, if site depths and sample metadata are adequate. An orthogonally confirmed signal would still require longitudinal functional evidence.

---
## Finding: Discovery statistics are not independent validation
Huang selected 70 nominal age associated sites per region from 1201 and 2180 assessed sites and fitted the clock in the same 39 controls. The diagnostic index used 35 and 87 nominal drug associated sites selected and weighted on the same data used to calculate its ROC areas of .884/.941.
-# [Huang et al., Figs. 3–4](<https://doi.org/10.1186/s13148-022-01300-z>)
### Criticism
At nominal .05, if every site were null and tests calibrated, the expected counts would be about 60 and 109 before selection. Dependence affects their dispersion; counts alone do not prove the null. Reusing training labels makes the performance optimistic; regional measurements in the same people are not independent replication. Toxicology at death is not a documented history of acquired tolerance, and the study has no cognitive outcome, pre exposure baseline, or cessation trajectory.
### Wishful Thinking
Independent validation and a robust association with measured brain function could justify examining epigenetic maintenance as a hypothesis. Neither a mitochondrial aging score nor its hypothetical modification establishes reversal of DXM or ketamine tolerance.

**Next question:** Prioritize adult longitudinal neuronal or circuit function and reproducible epigenetic measurements linked to established impairment, not unvalidated molecular age scores. No actionable intervention follows.
