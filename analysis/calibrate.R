#!/usr/bin/env Rscript
# How often each test fires over many simulated datasets.   Rscript analysis/calibrate.R <folder of simulated exports> [reps]
# A test with no real effect should reach p < 0.05 about 1 time in 20, and "supported" after Holm should be rare.
args <- commandArgs(trailingOnly = TRUE)
here <- dirname(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE)))
source(file.path(here, "analysis.R"))
REPS <- if (length(args) > 1) as.integer(args[2]) else 1000      # fewer shuffles than the study: this is a check of the code
dirs <- list.dirs(args[1], recursive = FALSE)
all <- do.call(rbind, lapply(dirs, function(d) {
  D <- load_data(d, file.path(d, "labels.csv"))
  five(D$test1, D$req, D$chats, TRUE)
}))
out <- do.call(rbind, lapply(HYPOTHESES, function(h) {
  x <- all[all$test == h, ]
  data.frame(test = h, datasets = nrow(x), share_p_below_05 = mean(x$p < 0.05, na.rm = TRUE),
             share_supported_or_surprise = mean(x$p_holm <= 0.05), median_effect = median(x$effect, na.rm = TRUE))
}))
print(out, row.names = FALSE)
cat("datasets with at least one test passing Holm:", mean(tapply(all$p_holm <= 0.05, rep(seq_along(dirs), each = 5), any)), "\n")
