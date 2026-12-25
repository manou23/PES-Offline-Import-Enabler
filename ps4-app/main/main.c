#include <SDL2/SDL.h>
#include <dirent.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

#define SCREEN_W 960
#define SCREEN_H 540
#define MAX_ENTRIES 64
#define PATH_MAX_LOCAL 512

typedef struct {
    char name[128];
    int is_dir;
} Entry;

static Entry entries[MAX_ENTRIES];
static int entry_count = 0;
static int selected = 0;
static int current_usb = 0;
static const char *usb_roots[] = { "/mnt/usb0", "/mnt/usb1" };

static void scan_usb(int index) {
    DIR *dir;
    struct dirent *item;
    char full[PATH_MAX_LOCAL];
    struct stat st;

    entry_count = 0;
    selected = 0;
    current_usb = index;
    dir = opendir(usb_roots[index]);
    if (!dir) return;

    while ((item = readdir(dir)) != NULL && entry_count < MAX_ENTRIES) {
        if (!strcmp(item->d_name, ".") || !strcmp(item->d_name, "..")) continue;
        snprintf(full, sizeof(full), "%s/%s", usb_roots[index], item->d_name);
        if (stat(full, &st) != 0) continue;
        strncpy(entries[entry_count].name, item->d_name, sizeof(entries[entry_count].name) - 1);
        entries[entry_count].name[sizeof(entries[entry_count].name) - 1] = '\0';
        entries[entry_count].is_dir = S_ISDIR(st.st_mode) ? 1 : 0;
        entry_count++;
    }
    closedir(dir);
}

static void draw_panel(SDL_Renderer *renderer, int x, int y, int w, int h, int r, int g, int b) {
    SDL_Rect rect = { x, y, w, h };
    SDL_SetRenderDrawColor(renderer, r, g, b, 255);
    SDL_RenderFillRect(renderer, &rect);
}

static void draw_text_stub(SDL_Renderer *renderer, int x, int y, int w, int h, int r, int g, int b) {
    /* Temporary visible text bars; a bundled Arabic-capable font is a later milestone. */
    draw_panel(renderer, x, y, w, h, r, g, b);
}

static void render(SDL_Renderer *renderer) {
    int i;
    SDL_SetRenderDrawColor(renderer, 13, 15, 23, 255);
    SDL_RenderClear(renderer);

    draw_panel(renderer, 24, 22, 912, 76, 30, 25, 48);
    draw_text_stub(renderer, 48, 45, 290, 10, 171, 117, 255);
    draw_text_stub(renderer, 48, 64, 190, 5, 110, 112, 130);

    draw_panel(renderer, 24, 116, 912, 370, 25, 29, 41);
    draw_text_stub(renderer, 48, 138, 210, 8, 100, 190, 255);

    for (i = 0; i < 2; i++) {
        int active = (i == current_usb);
        draw_panel(renderer, 48 + i * 190, 166, 170, 44,
                   active ? 91 : 43, active ? 54 : 49, active ? 150 : 62);
    }

    for (i = 0; i < 7; i++) {
        int y = 230 + i * 34;
        int idx = i;
        if (idx >= entry_count) break;
        if (idx == selected) draw_panel(renderer, 48, y - 5, 860, 28, 55, 43, 82);
        draw_panel(renderer, 64, y + 4, entries[idx].is_dir ? 12 : 8, 8,
                   entries[idx].is_dir ? 120 : 170, entries[idx].is_dir ? 170 : 170, 220);
        draw_text_stub(renderer, 92, y + 5, 250, 6, 150, 155, 170);
    }

    draw_panel(renderer, 24, 500, 912, 22, 35, 38, 50);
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
    scan_usb(0);

    while (running) {
        while (SDL_PollEvent(&event)) {
            if (event.type == SDL_QUIT) running = 0;
            if (event.type == SDL_CONTROLLERBUTTONDOWN) {
                switch (event.cbutton.button) {
                    case SDL_CONTROLLER_BUTTON_DPAD_UP:
                        if (selected > 0) selected--;
                        break;
                    case SDL_CONTROLLER_BUTTON_DPAD_DOWN:
                        if (selected + 1 < entry_count) selected++;
                        break;
                    case SDL_CONTROLLER_BUTTON_DPAD_LEFT:
                        scan_usb(0);
                        break;
                    case SDL_CONTROLLER_BUTTON_DPAD_RIGHT:
                        scan_usb(1);
                        break;
                    case SDL_CONTROLLER_BUTTON_B:
                        running = 0;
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
