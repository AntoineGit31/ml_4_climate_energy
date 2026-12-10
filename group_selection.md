# Selecting input groups for the Paris weather models

This document describes the exploratory experiment carried out on 30 November 2026. We wanted to determine whether each Paris weather variable should be predicted using only the corresponding variable from the other cities, or whether adding other weather variables improves the predictions. The experiment supports keeping one regression model per Paris target while allowing that model to use several input variables. Among the configurations tested, using all ten variables from the four source cities gave the lowest validation RMSE for every target.

These results concern the selection of inputs. They do not establish the final model or a universally optimal group for each target. The experiment used fixed model settings, a limited search for compact groups, and chronological validation. The years reserved for final testing were not evaluated.

Our starting architecture has ten separate models. For example, the original `blh` model predicts boundary layer height in Paris from `blh` in Berlin, Brest, London and Marseille. This gives four inputs and one output. The concern was that those four measurements might not contain enough information about the Paris value. Other variables could add useful information about the weather conditions at the source cities.

Adding variables also introduces possible redundancy and opportunities to fit patterns that do not generalise. We therefore compared predictions on later observations instead of assuming that either fewer inputs or more inputs must be better. A compact group would be useful if it retained most of the predictive performance with fewer inputs. The full set of available variables provided a reference for what the compact search might be leaving out.

A group is a set of input variable types, with all four source cities included for each type. The group `blh, u10, v10, ssrd`, for example, contains 16 columns: four cities multiplied by four variable types. Its output remains only Paris `blh`. Groups can overlap between targets. A variable selected for one model remains available to every other model. We did not combine several Paris targets into one model or use predictions from one model as inputs to another.

![Heatmap of the ten compact input groups. Rows are Paris targets and columns are input variables from the four source cities. Navy cells mark the required own variable; teal cells numbered 1, 2 and 3 show the order of accepted additions.](assets/group_selection_heatmap.png)

Read the heatmap across a row to see the inputs retained for one Paris model. Numbers show the order in which extra variables entered the group. Each coloured cell represents four city measurements, so three cells give 12 inputs and four cells give 16. This is a selection map, not a correlation matrix. Blank cells mean that the bounded search did not retain that variable, without establishing that it is uninformative.

All ten Paris variables were excluded from the inputs. Historical Paris values were used as training targets and evaluation references, which are necessary to learn and assess the reconstruction. Every input described conditions at the same timestamp as the target. No time lags, calendar variables, engineered weather indices or future observations were added. The task was reconstruction at the same hour, rather than forecasting a later hour.

A correlation matrix would help describe relationships, but it would not settle the input selection question. Pearson correlation measures a marginal linear relationship. A variable can have weak individual correlation with a target while helping through interactions with existing inputs. Conversely, two strongly correlated inputs can contain largely overlapping information. Shared seasonal cycles can also contribute to correlations between cities. Our selection criterion was the change in prediction error after adding an input group and retraining the model. We did not select groups by clustering a correlation matrix or by ranking permutation importance. Correlated inputs can also complicate the interpretation of individual importance scores, as explained in the [scikit-learn documentation on permutation importance](https://scikit-learn.org/stable/modules/permutation_importance.html).

The prepared data are described in [Readme.md](Readme.md). We loaded the ten feature archives in `data/` and their shared dates. Each archive contains an input matrix of shape `(350633, 4)` and a Paris target vector of shape `(350633,)`. Input city order is Berlin, Brest, London and Marseille. The observations cover consecutive hours from 1 January 1980 at 07:00 to 31 December 2019 at 23:00, using the dataset's UTC timestamps. The prepared arrays contain no missing or infinite values, and their timestamps match.

For the full input configuration, the four columns from each archive were concatenated in the order `skt, u10, v10, t2m, d2m, tcc, sp, tp, ssrd, blh`. This produced a matrix of shape `(350633, 40)`. Each target used its own Paris vector as `y`. A compact configuration selected whole blocks of four columns from this matrix. The experiment did not select individual cities separately within a variable type.

The chronological periods had distinct roles:

| Stage | Training observations | Evaluation observations | Purpose |
| :--- | :--- | :--- | :--- |
| Discovery | 1980 to 2004: 219,161 rows | 2005 to 2009: 43,824 rows | Compare input configurations and select compact groups |
| Later validation | 1980 to 2009: 262,985 rows | 2010 to 2014: 43,824 rows | Refit and compare the fixed groups on a later period |
| Reserved final test | No fit or evaluation performed at this stage | 2015 to 2019: 43,824 rows | Assess a later final choice of model and inputs |

Hourly observations near each other in time are dependent. Keeping evaluation observations later than the training observations gives a comparison relevant to reconstructing weather during a later station outage. We used explicit year masks, with no random allocation of rows between these periods. This follows the principle behind [chronological evaluation for time series](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-of-time-series-data).

The 2010 to 2014 period was excluded from compact group selection. However, its results were then used to compare the architectures and make a recommendation. It is therefore another validation period, not a final independent test. The five yearly scores within this period also reuse the same fitted model; they are useful checks of consistency, not five independent training experiments.

We first compared two input configurations for every target: the four columns of its own variable and the complete 40 columns. Both were fitted using ridge regression and gradient boosting in each chronological split. This gave 80 fits: ten targets multiplied by two input configurations, two model families and two splits. Using two model families helped check whether the value of extra variables was confined to one type of estimator.

Ridge regression used `StandardScaler()` followed by `Ridge(alpha=10)`. The scaler was fitted only on the training inputs for that fit and then reused on the evaluation inputs. Ridge provides a regularised linear reference, with scaling preventing the physical units of the columns from determining the relative strength of the regularisation.

The nonlinear reference was scikit-learn's [`HistGradientBoostingRegressor`](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html), which fits successive regression trees and can represent interactions between inputs. All its fits used the following settings, with other parameters left at their installed defaults:

```python
HistGradientBoostingRegressor(
    loss="squared_error",
    learning_rate=0.1,
    max_iter=160,
    max_leaf_nodes=31,
    min_samples_leaf=80,
    l2_regularization=1.0,
    early_stopping=False,
    random_state=42,
)
```

The tree inputs retained their original units. Early stopping was disabled, so the estimator did not introduce an automatic internal validation split and every fit used 160 boosting iterations. These settings were fixed across input configurations. They were not tuned separately for each target or group.

For both model families, each training target was standardised using its training mean and standard deviation. Predictions were transformed back to the target's original units before evaluation. No evaluation observations were used to estimate the input scaling or target scaling parameters. The prepared data files were not modified. No clipping or other prediction postprocessing was applied.

We recorded MAE, RMSE and R², along with MAE and RMSE for each evaluation year. RMSE was the criterion used to choose compact groups. For observations `y` and predictions `y_pred`, it is:

```text
RMSE = sqrt(mean((y - y_pred) ** 2))
```

RMSE gives greater weight to larger errors and matches the squared error objective used in these fits. It retains the target's physical unit. An RMSE in pascals cannot be compared directly with an RMSE in metres to rank the difficulty of different targets. The percentage improvements below compare configurations for the same target on exactly the same observations.

Compact groups were selected using gradient boosting on the discovery split only. We started with the target's own variable and reused its four-input baseline score from the initial comparison. At the first search round, each of the nine other variable types was added separately. Every candidate model was fitted from scratch on 1980 to 2004 and scored on 2005 to 2009. The candidate with the lowest RMSE was considered for retention.

The relative improvement was measured against the currently retained group:

```text
incremental_improvement = 1 - candidate_RMSE / current_group_RMSE
```

An addition was accepted if this quantity was at least `0.01`, meaning a relative RMSE reduction of at least 1%. After an accepted addition, the procedure tested each remaining variable on top of the expanded group. If even the best candidate failed the threshold, the search stopped. Otherwise it continued until three additions had been accepted. This limited a compact group to four variable types, or 16 columns. The 1% threshold was a practical stopping rule chosen for this screening experiment, not a statistical significance test or an optimised value.

This procedure is a form of [greedy forward selection](https://scikit-learn.org/stable/modules/generated/sklearn.feature_selection.SequentialFeatureSelector.html), applied to blocks of four city columns. It was implemented directly with the explicit chronological split. We did not call `SequentialFeatureSelector` with its default cross-validation settings. Once an input was retained, the procedure did not reconsider removing it, and the target's own variable was always retained.

The actual selection paths for pressure and boundary layer height illustrate the process. All RMSE values in this table were measured on the discovery period, 2005 to 2009. Each percentage compares a row with the preceding retained group for that target.

| Target | Retained input group | Discovery RMSE | Incremental improvement |
| :--- | :--- | ---: | ---: |
| `sp` | `sp` | 261.96 Pa | Baseline |
| `sp` | `sp, v10` | 126.01 Pa | 51.90% |
| `sp` | `sp, v10, u10` | 117.23 Pa | 6.96% |
| `sp` | `sp, v10, u10, t2m` | 114.43 Pa | 2.39% |
| `blh` | `blh` | 287.01 m | Baseline |
| `blh` | `blh, u10` | 267.52 m | 6.79% |
| `blh` | `blh, u10, v10` | 255.15 m | 4.62% |
| `blh` | `blh, u10, v10, ssrd` | 247.78 m | 2.89% |

For example, adding `v10` to `sp` means giving the Paris pressure model pressure and northward wind measurements from each of the four source cities, for eight inputs in total. It was the best first addition among the nine candidates. The next round compared eight possible additions to `sp, v10`, and selected `u10`. Both pressure and boundary layer height reached the maximum permitted group size. Their searches stopped because of the cap, without testing a fourth addition.

Precipitation illustrates the threshold stopping rule. Its retained group became `tp, u10, v10`. Adding `sp` next was the best remaining candidate, but reduced discovery RMSE by only approximately 0.78%, below the required 1%, so it was rejected. The same rule stopped `tcc` before adding `d2m`, whose incremental gain was about 0.58%, and stopped `ssrd` before adding `blh`, whose gain was about 0.85%. This does not establish that these rejected variables are useless; it records why they were excluded under the chosen rule.

After discovery, each selected compact group was fixed and its model was fitted again from scratch using all observations before 2010. It was then evaluated on 2010 to 2014. The four-input and full-input comparisons for that period used the same expanded training period and model settings. The later comparison therefore changed the input set while keeping the training dates, evaluation dates and estimator settings matched.

The complete experiment comprised 330 estimator fits. The initial comparisons accounted for 80. Compact selection tested 240 candidate additions, and the ten selected groups required ten further fits on the expanded training period. The compact groups were selected only with gradient boosting; we did not repeat their selection using ridge regression.

The main results are shown below. The compact and full-input percentages in the final two columns use the same baseline: the gradient boosting model using only the target's own variable, fitted before 2010 and evaluated on 2010 to 2014. A positive percentage means lower RMSE. The earlier full-input column shows the corresponding comparison for the discovery split.

```text
RMSE reduction (%) = 100 * (1 - configuration_RMSE / own_variable_RMSE)
```

![Horizontal bar chart comparing validation RMSE reductions for compact groups and all 40 inputs for each Paris target. All 40 inputs give larger reductions for every target on 2010 to 2014.](assets/group_selection_rmse_comparison.png)

Compare the two bars within each row. Both measure improvement over that target's four-input baseline on the same validation hours. A longer bar means a larger relative error reduction. The full input set improves on every compact group, although the gap is small for `u10` and `sp`. These percentages describe improvements between configurations; they do not establish that every target is predicted accurately in absolute terms.

| Paris target | Selected compact input group | All 40 inputs: reduction on 2005 to 2009 | Compact group: reduction on 2010 to 2014 | All 40 inputs: reduction on 2010 to 2014 |
| :--- | :--- | ---: | ---: | ---: |
| `skt` | `skt, v10, u10, d2m` | 16.3% | 12.3% | 17.1% |
| `t2m` | `t2m, v10, u10, blh` | 16.4% | 12.5% | 16.6% |
| `d2m` | `d2m, v10, u10, t2m` | 14.6% | 8.7% | 12.2% |
| `u10` | `u10, v10, sp, skt` | 20.6% | 19.4% | 20.0% |
| `v10` | `v10, sp, u10, d2m` | 29.3% | 30.3% | 32.3% |
| `sp` | `sp, v10, u10, t2m` | 57.9% | 55.1% | 56.0% |
| `tcc` | `tcc, u10, v10` | 6.7% | 5.4% | 8.2% |
| `tp` | `tp, u10, v10` | 5.0% | 3.7% | 5.2% |
| `ssrd` | `ssrd, u10, v10` | 9.4% | 8.0% | 11.1% |
| `blh` | `blh, u10, v10, ssrd` | 18.3% | 14.2% | 18.4% |

Both the compact group and all 40 inputs improved RMSE over the own-variable baseline for every target in each individual year from 2010 through 2014. The full input configuration also had lower aggregate RMSE than the compact group for every target. Ridge regression likewise benefited from all 40 inputs for all ten targets in the later period, with RMSE reductions ranging from approximately 3.5% for `ssrd` to 55.2% for `sp`. This gives evidence that the benefit of other variables was not confined to the chosen tree model.

For `blh`, the later-period RMSE was 288.91 m with four inputs, 247.94 m with the compact group and 235.71 m with all 40 inputs. For `sp`, the corresponding errors were 240.64 Pa, 108.07 Pa and 105.77 Pa. The pressure compact group retained most of the observed gain. For `u10`, compact-group RMSE was only approximately 0.76% higher than full-input RMSE, making it another useful candidate if reducing the number of inputs matters. These comparisons use the later validation period; they are not final test scores.

The wind components repeatedly entered the selected groups. This is an empirical finding about predictive information in these data and models. It does not establish a causal explanation, and it does not imply that variables should be divided into exclusive physical families. A manually chosen group containing only similar temperature variables, for example, would not reproduce the temperature groups found in this search.

Precipitation requires particular care when interpreting the improvement. On 2010 to 2014, its RMSE decreased from approximately 0.294 mm with its own variable to 0.279 mm with all inputs, while R² increased from approximately 0.020 to 0.119. The improvement was consistent, but the tested model still explained only a limited share of the variation relative to the evaluation-period mean reference used by R².

We also evaluated precipitation on observations whose true value was at least 0.1 mm. This threshold was used only to define an evaluation subset, not to filter training data or supply an input. On that subset, RMSE decreased from approximately 0.775 mm to 0.716 mm, and MAE decreased from approximately 0.464 mm to 0.420 mm, when moving from four to 40 inputs. The improvement therefore also appeared during wetter observations.

Overall precipitation MAE needs a separate reference because dry observations are frequent. A predictor that always returned zero had MAE of approximately 0.077 mm on 2010 to 2014, compared with approximately 0.108 mm for the full-input gradient boosting model. Its RMSE was worse, approximately 0.307 mm compared with 0.279 mm. The different rankings show why the main evaluation criterion must be decided before final selection. These groups were chosen for RMSE using models trained with squared error; they have not been optimised for MAE or rain occurrence detection.

The compact groups should be described as candidates found by this procedure, not as perfect groups. The search forced the own variable to remain, treated four cities as an inseparable block, and allowed at most three additions. It did not revisit earlier choices or test all combinations. If two variables are useful mainly when introduced together, a search based on one addition at a time can miss them. With the own variable mandatory, there are 512 possible subsets of the other nine variable types, and this experiment did not exhaust that space.

Input selection also depends on the estimator, its settings, the loss and the evaluation period. The fixed settings made the comparisons controlled, but they did not give each architecture its best possible tuning. Only one chronological discovery split was used to choose the compact groups. We did not estimate uncertainty with temporal block resampling or perform significance tests. Consistent yearly improvements strengthen the observation, but do not prove that the same ranking will hold on the reserved years or with another model family.

The evidence supports using ten separate regressors with all 40 available source-city inputs as the main architecture to develop next. The four-input models remain useful baselines, and the compact groups provide alternatives for testing a smaller model. Any later pruning should be judged against the full-input model using matched validation periods and a declared error criterion. Final model and input choices must be fixed before evaluating the reserved 2015 to 2019 period.

The experiment was run with Python 3.12.0, NumPy 2.5.5, SciPy 1.18.1 and scikit-learn 1.8.0, with numerical thread pools limited to four threads. The fitted estimators were temporary and were not saved as project models. The original preprocessing code, prepared arrays and notebooks were left unchanged by this experiment.

The original machine-readable records were written outside the project to `%TEMP%/weather_feature_analysis_20261130/`. `screen.json` contains the initial comparisons, metrics, yearly results and fit times. `groups.json` contains every tested addition, accepted or rejected decisions, and later validation metrics. `summary.json` contains the protocol and principal results. The temporary scripts were `%TEMP%/weather_feature_screen_20261130.py` and `%TEMP%/weather_feature_groups_20261130.py`. These files are local experimental records, not versioned project assets; this document preserves the procedure and reported findings within the project.
