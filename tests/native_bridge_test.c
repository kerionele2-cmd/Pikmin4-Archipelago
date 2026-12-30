#include "p4ap_bridge.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv) {
    P4APItem items[2];
    char session[256];
    size_t count = 0;
    int64_t checks[] = {1347109120};
    assert(argc == 3);
    assert(!p4ap_read_items(argv[1], session, sizeof session, NULL, 0, &count));
    assert(count == 1);
    assert(p4ap_read_items(argv[1], session, sizeof session, items, 2, &count));
    assert(count == 1 && items[0].index == 0 && items[0].item == 42);
    assert(!strcmp(session, "{\"seed\":\"test\",\"team\":0,\"slot\":1}"));
    assert(p4ap_publish_checks(argv[1], session, checks, 1, 0));
    assert(p4ap_publish_checks(argv[1], session, checks, 1, 1));
    assert(p4ap_record_check(argv[1], argv[2], session, 1347109120, 0));
    assert(p4ap_has_check(argv[2], session, 1347109120));
    assert(!p4ap_has_check(argv[2], session, 1347109121));
    assert(p4ap_record_check(argv[1], argv[2], session, 1347109121, 1));
    assert(p4ap_has_check(argv[2], session, 1347109121));
    assert(!p4ap_has_check(argv[2], session, 1347109122));
    assert(!p4ap_has_check(argv[2], "{\"seed\":\"other\",\"team\":0,\"slot\":1}", 1347109120));
    assert(p4ap_record_check(argv[1], argv[2], session, 1347109120, 0));
    assert(!p4ap_record_check(argv[1], argv[2], "{\"seed\":\"other\",\"team\":0,\"slot\":1}", 1347109122, 0));
    puts("Native bridge OK");
    return 0;
}
