(() => {
  "use strict";

  const reviewNode = document.getElementById("review-data");
  const statusNode = document.getElementById("decision-status");
  const downloadButton = document.getElementById("download-decisions");
  const review = JSON.parse(reviewNode.textContent);
  const binding = JSON.parse(document.getElementById("review-binding").textContent);
  const groups = Array.from(document.querySelectorAll(".decision-group[data-suggestion-id]"));

  function selectedDecisions() {
    return groups.flatMap((group) => {
      const choice = group.querySelector('input[type="radio"]:checked')?.value;
      if (choice !== "apply" && choice !== "reject") return [];
      return [{ suggestion_id: group.dataset.suggestionId, choice }];
    });
  }

  function updateStatus() {
    const decisions = selectedDecisions();
    const applied = decisions.filter((decision) => decision.choice === "apply").length;
    const rejected = decisions.filter((decision) => decision.choice === "reject").length;
    const undecided = groups.length - decisions.length;

    if (groups.length === 0) {
      statusNode.textContent = "There are no suggested changes to decide.";
      return;
    }

    statusNode.textContent = `${undecided} undecided; ${applied} marked Apply; ${rejected} marked Reject.`;
  }

  document.querySelectorAll(".decision-group input[type=radio]").forEach((radio) => {
    radio.addEventListener("change", updateStatus);
  });

  downloadButton.addEventListener("click", () => {
    const decisionsFile = {
      schema_version: "1.0",
      review_id: review.review_id,
      prompt_sha256: review.prompt_sha256,
      findings_sha256: binding.findings_sha256,
      decisions: selectedDecisions(),
    };
    const blob = new Blob([`${JSON.stringify(decisionsFile, null, 2)}\n`], {
      type: "application/json;charset=utf-8",
    });
    const downloadUrl = URL.createObjectURL(blob);
    const link = document.createElement("a");
    const safeReviewId = String(review.review_id).replace(/[^a-zA-Z0-9_-]/g, "_");
    link.href = downloadUrl;
    link.download = `decisions-${safeReviewId}.json`;
    link.hidden = true;
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(downloadUrl), 1000);
  });

  updateStatus();
})();
