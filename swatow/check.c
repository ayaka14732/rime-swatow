// 由 check.py 編譯執行：部署後逐例開新會話、輸入按鍵，每例印出一行以 Tab 分隔的前十個候選，候選文字與提示之間以 0x1f 分隔。
// 方案參數可寫成「方案+選項」，在輸入前開啟該選項（如 swatow+simplification）。
#include <rime_api.h>
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv) {
  if (argc < 3 || argc % 2 == 0) return 2;
  RimeApi *api = rime_get_api();
  RIME_STRUCT(RimeTraits, traits);
  traits.app_name = "rime.swatow.check";
  traits.shared_data_dir = argv[1];
  traits.user_data_dir = argv[2];
  traits.min_log_level = 2;
  // 空字串表示日誌只寫到 stderr，不在暫存目錄留檔。
  traits.log_dir = "";
  api->setup(&traits);
  api->deployer_initialize(&traits);
  api->initialize(&traits);
  if (!api->deploy()) return 1;
  for (int i = 3; i < argc; i += 2) {
    RimeSessionId id = api->create_session();
    char schema[64];
    snprintf(schema, sizeof schema, "%s", argv[i]);
    char *option = strchr(schema, '+');
    if (option) *option++ = '\0';
    api->select_schema(id, schema);
    if (option) api->set_option(id, option, True);
    for (const char *p = argv[i + 1]; *p; ++p) api->process_key(id, *p, 0);
    RimeCandidateListIterator it = {0};
    if (api->candidate_list_begin(id, &it)) {
      while (api->candidate_list_next(&it) && it.index < 10)
        printf("%s%s\x1f%s", it.index ? "\t" : "", it.candidate.text, it.candidate.comment ? it.candidate.comment : "");
      api->candidate_list_end(&it);
    }
    putchar('\n');
    api->destroy_session(id);
  }
  api->finalize();
  return 0;
}
