#define _DEFAULT_SOURCE

/*
 * Read-only PS4 USB inventory prototype.
 * No game save paths are accessed and no USB files are modified.
 */
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>

#define MAX_USB_PORTS 8
#define MAX_ITEMS 128
#define MAX_NAME 256

static const char *usb_mounts[MAX_USB_PORTS] = {
    "/mnt/usb0", "/mnt/usb1", "/mnt/usb2", "/mnt/usb3",
    "/mnt/usb4", "/mnt/usb5", "/mnt/usb6", "/mnt/usb7"
};

static void scan_mount(FILE *report, const char *mount_path) {
    DIR *dir = opendir(mount_path);
    struct dirent *entry;
    unsigned int count = 0;

    if (dir == NULL) {
        return;
    }

    fprintf(report, "\nUSB mount: %s\n", mount_path);
    while ((entry = readdir(dir)) != NULL && count < MAX_ITEMS) {
        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        fprintf(report, "  %s\n", entry->d_name);
        count++;
    }
    if (count == MAX_ITEMS) {
        fprintf(report, "  [listing capped at %u entries]\n", MAX_ITEMS);
    }
    if (count == 0) {
        fprintf(report, "  [no visible entries]\n");
    }
    closedir(dir);
}

int main(void) {
    const char *data_dir = "/data/pes-offline-import-enabler";
    const char *report_path = "/data/pes-offline-import-enabler/usb-scan.txt";
    struct stat st;
    FILE *report;
    unsigned int i;
    unsigned int found = 0;
    time_t now = time(NULL);

    if (stat(data_dir, &st) != 0) {
        (void)mkdir(data_dir, 0777);
    }

    report = fopen(report_path, "w");
    if (report == NULL) {
        return 1;
    }

    fprintf(report, "PES Offline Import Enabler - USB inventory\n");
    fprintf(report, "Read-only diagnostic; no save files are modified.\n");
    fprintf(report, "Timestamp: %lld\n", (long long)now);

    for (i = 0; i < MAX_USB_PORTS; i++) {
        DIR *probe = opendir(usb_mounts[i]);
        if (probe != NULL) {
            found++;
            closedir(probe);
            scan_mount(report, usb_mounts[i]);
        }
    }

    if (found == 0) {
        fprintf(report, "\nNo candidate USB mount points were accessible.\n");
        fprintf(report, "The mount-point table must be verified on the target console.\n");
    }

    fclose(report);
    return 0;
}
