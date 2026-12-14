from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "src/features/conceptStudio/story/scenes"

maps = {
  "dsa.ts": ("DSA_SCENES", [
    ("dsa-array", "scene_dsa_array"), ("dsa-list", "scene_dsa_list"), ("dsa-stack", "scene_dsa_stack"),
    ("dsa-queue", "scene_dsa_queue"), ("dsa-hash", "scene_dsa_hash"), ("dsa-search", "scene_dsa_search"),
    ("dsa-bst", "scene_dsa_bst"), ("dsa-bfs", "scene_dsa_bfs"), ("dsa-merge", "scene_dsa_merge"), ("dsa-heap", "scene_dsa_heap"),
  ]),
  "database.ts": ("DB_SCENES", [
    ("db-pages", "scene_db_pages"), ("db-btree", "scene_db_btree"), ("db-plan", "scene_db_plan"),
    ("db-join", "scene_db_join"), ("db-wal", "scene_db_wal"), ("db-isolation", "scene_db_isolation"),
    ("db-locks", "scene_db_locks"), ("db-replica", "scene_db_replica"), ("db-pool", "scene_db_pool"), ("db-split", "scene_db_split"),
  ]),
  "ml.ts": ("ML_SCENES", [
    ("ml-step", "scene_ml_step"), ("ml-holdout", "scene_ml_holdout"), ("ml-overfit", "scene_ml_overfit"),
    ("ml-features", "scene_ml_features"), ("ml-threshold", "scene_ml_threshold"), ("ml-forward", "scene_ml_forward"),
    ("ml-backward", "scene_ml_backward"), ("ml-neighbors", "scene_ml_neighbors"), ("ml-serve", "scene_ml_serve"), ("ml-batch", "scene_ml_batch"),
  ]),
  "cloud.ts": ("CLOUD_SCENES", [
    ("cloud-balance", "scene_cloud_balance"), ("cloud-replicas", "scene_cloud_replicas"), ("cloud-queue", "scene_cloud_queue"),
    ("cloud-objects", "scene_cloud_objects"), ("cloud-leader", "scene_cloud_leader"), ("cloud-lag", "scene_cloud_lag"),
    ("cloud-cache", "scene_cloud_cache"), ("cloud-shard", "scene_cloud_shard"), ("cloud-failover", "scene_cloud_failover"), ("cloud-region", "scene_cloud_region"),
  ]),
  "systemDesign.ts": ("SD_SCENES", [
    ("sd-short", "scene_sd_short"), ("sd-feed", "scene_sd_feed"), ("sd-rate", "scene_sd_rate"),
    ("sd-chat", "scene_sd_chat"), ("sd-search", "scene_sd_search"), ("sd-upload", "scene_sd_upload"),
    ("sd-idempotent", "scene_sd_idempotent"), ("sd-ring", "scene_sd_ring"), ("sd-pressure", "scene_sd_pressure"), ("sd-reads", "scene_sd_reads"),
  ]),
  "softwareEng.ts": ("SE_SCENES", [
    ("se-commit", "scene_se_commit"), ("se-review", "scene_se_review"), ("se-ci", "scene_se_ci"),
    ("se-tests", "scene_se_tests"), ("se-deploy", "scene_se_deploy"), ("se-flag", "scene_se_flag"),
    ("se-log", "scene_se_log"), ("se-contract", "scene_se_contract"), ("se-seam", "scene_se_seam"), ("se-incident", "scene_se_incident"),
  ]),
  "security.ts": ("SEC_SCENES", [
    ("sec-verifier", "scene_sec_verifier"), ("sec-session", "scene_sec_session"), ("sec-query", "scene_sec_query"),
    ("sec-text", "scene_sec_text"), ("sec-tls", "scene_sec_tls"), ("sec-cert", "scene_sec_cert"),
    ("sec-firewall", "scene_sec_firewall"), ("sec-privilege", "scene_sec_privilege"), ("sec-identity", "scene_sec_identity"),
    ("sec-isolation", "scene_sec_isolation"),
  ]),
}

for fn, (name, pairs) in maps.items():
    path = ROOT / fn
    text = path.read_text(encoding="utf-8")
    if f"export const {name}" in text:
        print("skip", fn)
        continue
    body = ",\n".join(f'  "{lid}": {func}' for lid, func in pairs)
    text += f"\n\nexport const {name}: Record<string, (ctx: Ctx) => SceneGraph> = {{\n{body},\n}};\n"
    path.write_text(text, encoding="utf-8")
    print("appended", fn, name)
