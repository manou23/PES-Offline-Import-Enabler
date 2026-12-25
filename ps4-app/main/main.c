#include <SDL2/SDL.h>
#include <dirent.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

#define SCREEN_W 960
#define SCREEN_H 540
#define MAX_ENTRIES 128
#define MAX_NAME 128
#define MAX_PATH_LOCAL 512
#define MAX_DEPTH 16
#define VISIBLE_ROWS 7

typedef struct {
    char name[MAX_NAME];
    uint64_t size;
    int is_dir;
} Entry;

static Entry entries[MAX_ENTRIES];
static int entry_count = 0;
static int selected = 0;
static int current_usb = 0;
static int scroll_offset = 0;
static int depth = 0;
static char current_path[MAX_PATH_LOCAL];
static const char *usb_roots[] = { "/mnt/usb0", "/mnt/usb1" };
static char status_line[96] = "READY - READ ONLY";
static int preview_open = 0;
static int preview_count = 0;
static uint8_t preview_data[64];
static char preview_name[MAX_NAME];

static void set_status(const char *message) {
    snprintf(status_line, sizeof(status_line), "%s", message);
}

static int join_path(char *out, size_t cap, const char *base, const char *name) {
    int n = snprintf(out, cap, "%s/%s", base, name);
    return n > 0 && (size_t)n < cap;
}

static void scan_current(void) {
    DIR *dir;
    struct dirent *item;
    char full[MAX_PATH_LOCAL];
    struct stat st;

    entry_count = 0;
    selected = 0;
    scroll_offset = 0;
    dir = opendir(current_path);
    if (!dir) {
        snprintf(status_line, sizeof(status_line), "OPEN FAILED: %s", strerror(errno));
        return;
    }

    while ((item = readdir(dir)) != NULL && entry_count < MAX_ENTRIES) {
        if (!strcmp(item->d_name, ".") || !strcmp(item->d_name, "..")) continue;
        if (!join_path(full, sizeof(full), current_path, item->d_name)) continue;
        /* lstat + symlink rejection keeps browsing inside ordinary directory entries. */
        if (lstat(full, &st) != 0 || S_ISLNK(st.st_mode)) continue;
        strncpy(entries[entry_count].name, item->d_name, MAX_NAME - 1);
        entries[entry_count].name[MAX_NAME - 1] = '\0';
        entries[entry_count].is_dir = S_ISDIR(st.st_mode) ? 1 : 0;
        entries[entry_count].size = entries[entry_count].is_dir ? 0 : (uint64_t)st.st_size;
        entry_count++;
    }
    closedir(dir);
    snprintf(status_line, sizeof(status_line), "%d ITEMS - READ ONLY", entry_count);
}

static void select_usb(int index) {
    current_usb = index;
    depth = 0;
    snprintf(current_path, sizeof(current_path), "%s", usb_roots[index]);
    scan_current();
}

static void go_parent(void) {
    char *last;
    if (depth <= 0) {
        set_status("USB ROOT - CANNOT GO UP");
        return;
    }
    last = strrchr(current_path, '/');
    if (!last) {
        select_usb(current_usb);
        return;
    }
    *last = '\0';
    depth--;
    scan_current();
}

static void enter_selected(void) {
    char next[MAX_PATH_LOCAL];
    FILE *file;
    size_t got;
    if (selected < 0 || selected >= entry_count) return;
    if (!entries[selected].is_dir) {
        if (!join_path(next, sizeof(next), current_path, entries[selected].name)) {
            set_status("PATH TOO LONG");
            return;
        }
        file = fopen(next, "rb");
        if (!file) {
            snprintf(status_line, sizeof(status_line), "READ FAILED: %s", strerror(errno));
            return;
        }
        got = fread(preview_data, 1, sizeof(preview_data), file);
        if (ferror(file)) {
            fclose(file);
            set_status("FILE READ FAILED");
            return;
        }
        fclose(file);
        preview_count = (int)got;
        snprintf(preview_name, sizeof(preview_name), "%s", entries[selected].name);
        preview_open = 1;
        set_status("READ ONLY PREVIEW - FIRST 64 BYTES");
        return;
    }
    if (depth >= MAX_DEPTH) {
        set_status("MAX FOLDER DEPTH REACHED");
        return;
    }
    if (!join_path(next, sizeof(next), current_path, entries[selected].name)) {
        set_status("PATH TOO LONG");
        return;
    }
    if (strlen(next) >= sizeof(current_path)) {
        set_status("PATH TOO LONG");
        return;
    }
    snprintf(current_path, sizeof(current_path), "%s", next);
    depth++;
    scan_current();
}

static const char *glyph(char ch) {
    switch (ch) {
        case 'A': return "010101111101101"; case 'B': return "110101110101110";
        case 'C': return "011100100100011"; case 'D': return "110101101101110";
        case 'E': return "111100110100111"; case 'F': return "111100110100100";
        case 'G': return "011100101101011"; case 'H': return "101101111101101";
        case 'I': return "111010010010111"; case 'J': return "001001001101010";
        case 'K': return "101101110101101"; case 'L': return "100100100100111";
        case 'M': return "101111111101101"; case 'N': return "101111111111101";
        case 'O': return "010101101101010"; case 'P': return "110101110100100";
        case 'Q': return "010101101111011"; case 'R': return "110101110101101";
        case 'S': return "011100010001110"; case 'T': return "111010010010010";
        case 'U': return "101101101101111"; case 'V': return "101101101101010";
        case 'W': return "101101111111101"; case 'X': return "101101010101101";
        case 'Y': return "101101010010010"; case 'Z': return "111001010100111";
        case '0': return "111101101101111"; case '1': return "010110010010111";
        case '2': return "110001010100111"; case '3': return "110001010001110";
        case '4': return "101101111001001"; case '5': return "111100110001110";
        case '6': return "011100110101010"; case '7': return "111001010010010";
        case '8': return "010101010101010"; case '9': return "010101011001110";
        case '.': return "000000000000010"; case '-': return "000000111000000";
        case '_': return "000000000000111"; case '/': return "001001010100100";
        case ':': return "000010000010000"; default: return "000000000000000";
    }
}

static void draw_text(SDL_Renderer *renderer, int x, int y, const char *value,
                      int scale, int r, int g, int b) {
    int i, row, col;
    SDL_SetRenderDrawColor(renderer, r, g, b, 255);
    for (i = 0; value[i] != '\0'; i++) {
        char ch = value[i];
        const char *bits;
        if (ch >= 'a' && ch <= 'z') ch = (char)(ch - 'a' + 'A');
        bits = glyph(ch);
        for (row = 0; row < 5; row++) {
            for (col = 0; col < 3; col++) {
                if (bits[row * 3 + col] == '1') {
                    SDL_Rect pixel = { x + col * scale, y + row * scale, scale - 1, scale - 1 };
                    SDL_RenderFillRect(renderer, &pixel);
                }
            }
        }
        x += 4 * scale;
    }
}

static void draw_panel(SDL_Renderer *renderer, int x, int y, int w, int h,
                       int r, int g, int b) {
    SDL_Rect rect = { x, y, w, h };
    SDL_SetRenderDrawColor(renderer, r, g, b, 255);
    SDL_RenderFillRect(renderer, &rect);
}

static void render(SDL_Renderer *renderer) {
    int i;
    char path_label[100];
    SDL_SetRenderDrawColor(renderer, 13, 15, 23, 255);
    SDL_RenderClear(renderer);

    draw_panel(renderer, 24, 22, 912, 76, 30, 25, 48);
    draw_text(renderer, 48, 42, "PES 2021 MOD MANAGER", 4, 190, 145, 255);
    draw_text(renderer, 50, 70, "USB FILE BROWSER - READ ONLY", 2, 150, 153, 175);

    draw_panel(renderer, 24, 116, 912, 370, 25, 29, 41);
    draw_text(renderer, 48, 132, "USB STORAGE", 3, 100, 190, 255);
    draw_panel(renderer, 48, 158, 170, 38, current_usb == 0 ? 91 : 43,
               current_usb == 0 ? 54 : 49, current_usb == 0 ? 150 : 62);
    draw_panel(renderer, 232, 158, 170, 38, current_usb == 1 ? 91 : 43,
               current_usb == 1 ? 54 : 49, current_usb == 1 ? 150 : 62);
    draw_text(renderer, 80, 169, "USB 0", 3, 245, 245, 255);
    draw_text(renderer, 264, 169, "USB 1", 3, 245, 245, 255);

    snprintf(path_label, sizeof(path_label), "PATH %s", current_path);
    draw_text(renderer, 48, 210, path_label, 2, 150, 190, 220);

    for (i = 0; i < VISIBLE_ROWS; i++) {
        int idx = scroll_offset + i;
        int y = 238 + i * 32;
        char detail[32];
        if (idx >= entry_count) break;
        if (idx == selected) draw_panel(renderer, 48, y - 4, 860, 27, 55, 43, 82);
        draw_panel(renderer, 62, y + 5, 8, 8,
                   entries[idx].is_dir ? 120 : 170,
                   entries[idx].is_dir ? 170 : 170, 220);
        draw_text(renderer, 82, y + 2, entries[idx].name, 2, 220, 222, 235);
        if (entries[idx].is_dir) snprintf(detail, sizeof(detail), "FOLDER");
        else snprintf(detail, sizeof(detail), "%llu B", (unsigned long long)entries[idx].size);
        draw_text(renderer, 710, y + 2, detail, 2, 145, 150, 170);
    }

    draw_panel(renderer, 24, 500, 912, 22, 35, 38, 50);
    draw_text(renderer, 36, 507, "UP DOWN MOVE  CROSS OPEN  CIRCLE BACK  LEFT RIGHT USB",
              2, 165, 168, 185);
    draw_text(renderer, 690, 482, status_line, 1, 170, 190, 170);
    if (preview_open) {
        int row, col;
        char line[64];
        draw_panel(renderer, 120, 142, 720, 280, 17, 19, 30);
        draw_panel(renderer, 120, 142, 720, 42, 65, 39, 94);
        draw_text(renderer, 142, 157, "READ ONLY FILE PREVIEW", 3, 245, 240, 255);
        draw_text(renderer, 142, 202, preview_name, 2, 190, 200, 220);
        for (row = 0; row < 4; row++) {
            int used = 0;
            line[0] = '\0';
            for (col = 0; col < 16; col++) {
                int idx = row * 16 + col;
                int n;
                if (idx >= preview_count) break;
                n = snprintf(line + used, sizeof(line) - (size_t)used,
                             "%s%02X", col ? " " : "", preview_data[idx]);
                if (n < 0 || (size_t)n >= sizeof(line) - (size_t)used) break;
                used += n;
            }
            draw_text(renderer, 142, 236 + row * 30, line, 2, 150, 205, 255);
        }
        draw_text(renderer, 142, 370, "B BACK  A CLOSE", 2, 190, 170, 220);
    }
    SDL_RenderPresent(renderer);
}

int main(int argc, char **argv) {
    SDL_Window *window = NULL;
    SDL_Renderer *renderer = NULL;
    SDL_GameController *pad = NULL;
    SDL_Event event;
    int running = 1;

    (void)argc; (void)argv;
    if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_GAMECONTROLLER) != 0) return 1;
    window = SDL_CreateWindow("PES 2021 Mod Manager", SDL_WINDOWPOS_CENTERED,
                              SDL_WINDOWPOS_CENTERED, SCREEN_W, SCREEN_H, SDL_WINDOW_SHOWN);
    if (!window) { SDL_Quit(); return 2; }
    renderer = SDL_CreateRenderer(window, -1, SDL_RENDERER_SOFTWARE);
    if (!renderer) { SDL_DestroyWindow(window); SDL_Quit(); return 3; }

    if (SDL_NumJoysticks() > 0 && SDL_IsGameController(0)) pad = SDL_GameControllerOpen(0);
    select_usb(0);

    while (running) {
        while (SDL_PollEvent(&event)) {
            if (event.type == SDL_QUIT) running = 0;
            if (event.type == SDL_CONTROLLERBUTTONDOWN) {
                switch (event.cbutton.button) {
                    case SDL_CONTROLLER_BUTTON_DPAD_UP:
                        if (selected > 0) selected--;
                        if (selected < scroll_offset) scroll_offset = selected;
                        break;
                    case SDL_CONTROLLER_BUTTON_DPAD_DOWN:
                        if (selected + 1 < entry_count) selected++;
                        if (selected >= scroll_offset + VISIBLE_ROWS)
                            scroll_offset = selected - VISIBLE_ROWS + 1;
                        break;
                    case SDL_CONTROLLER_BUTTON_DPAD_LEFT:
                        select_usb(0);
                        break;
                    case SDL_CONTROLLER_BUTTON_DPAD_RIGHT:
                        select_usb(1);
                        break;
                    case SDL_CONTROLLER_BUTTON_A:
                        if (preview_open) preview_open = 0;
                        else enter_selected();
                        break;
                    case SDL_CONTROLLER_BUTTON_B:
                        if (preview_open) preview_open = 0;
                        else if (depth > 0) go_parent();
                        else running = 0;
                        break;
                    case SDL_CONTROLLER_BUTTON_Y:
                        scan_current();
                        break;
                    default:
                        break;
                }
            }
        }
        render(renderer);
        SDL_Delay(16);
    }

    if (pad) SDL_GameControllerClose(pad);
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();
    return 0;
}
