#define _DEFAULT_SOURCE
#define main pes_offline_import_enabler_main
#include "../src/main.c"
#undef main

#include <assert.h>
#include <unistd.h>

static void make_file(const char *dir, const char *name) {
    char path[512];
    FILE *f;
    int n = snprintf(path, sizeof(path), "%s/%s", dir, name);
    assert(n > 0 && (size_t)n < sizeof(path));
    f = fopen(path, "w");
    assert(f != NULL);
    fputs("fixture", f);
    fclose(f);
}

int main(void) {
    char template[] = "/tmp/pes-usb-scan-XXXXXX";
    char *dir = mkdtemp(template);
    char path[512];
    FILE *report;
    char output[4096];
    size_t n;

    assert(dir != NULL);
    make_file(dir, "EDIT00000000");
    make_file(dir, "uniforms.zip");
    report = tmpfile();
    assert(report != NULL);

    scan_mount(report, dir);
    rewind(report);
    n = fread(output, 1, sizeof(output) - 1, report);
    output[n] = '\0';

    assert(strstr(output, "USB mount:") != NULL);
    assert(strstr(output, "EDIT00000000") != NULL);
    assert(strstr(output, "uniforms.zip") != NULL);
    assert(strstr(output, "[no visible entries]") == NULL);
    fclose(report);

    assert(snprintf(path, sizeof(path), "%s/EDIT00000000", dir) > 0);
    unlink(path);
    assert(snprintf(path, sizeof(path), "%s/uniforms.zip", dir) > 0);
    unlink(path);
    rmdir(dir);
    return 0;
}
