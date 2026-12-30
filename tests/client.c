// WayPrism is distributed under Apache-2.0. See LICENSE and NOTICE.
// Modified by WayPrism contributors from Blood Wayland 0.1.8. See NOTICE.
// Independent libwayland peer. No SDK, instrumentation or diagnostic output.
#define _GNU_SOURCE
#include <assert.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
#include <wayland-client.h>
#include "xdg-client.h"

static struct wl_compositor *compositor;
static struct wl_shm *shm;
static struct xdg_wm_base *wm;
static uint32_t serial;
static int configured, done;

static void global(void *data, struct wl_registry *reg, uint32_t id,
                   const char *name, uint32_t version)
{
    if (!strcmp(name, "wl_compositor"))
        compositor = wl_registry_bind(reg, id, &wl_compositor_interface, 1);
    if (!strcmp(name, "wl_shm"))
        shm = wl_registry_bind(reg, id, &wl_shm_interface, 1);
    if (!strcmp(name, "xdg_wm_base"))
        wm = wl_registry_bind(reg, id, &xdg_wm_base_interface, 1);
}

static void configure(void *data, struct xdg_surface *role, uint32_t value)
{
    serial = value;
    configured = 1;
}

static void frame(void *data, struct wl_callback *callback, uint32_t timestamp)
{
    done = 1;
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    struct wl_display *display = wl_display_connect(NULL);
    assert(display);
    struct wl_registry *registry = wl_display_get_registry(display);
    wl_registry_add_listener(registry, &(struct wl_registry_listener){.global = global}, NULL);
    assert(wl_display_roundtrip(display) >= 0 && compositor && wm && shm);

    struct wl_surface *surface = wl_compositor_create_surface(compositor);
    struct xdg_surface *role = xdg_wm_base_get_xdg_surface(wm, surface);
    xdg_surface_add_listener(role, &(struct xdg_surface_listener){configure}, NULL);
    struct xdg_toplevel *top = xdg_surface_get_toplevel(role);
    xdg_toplevel_set_title(top, "private test title");
    wl_surface_commit(surface);
    while (!configured)
        assert(wl_display_dispatch(display) >= 0);
    if (!strncmp(argv[1], "recreate", 8)) {
        // Like FFplay under Cage, replace the role before the first buffer.
        xdg_surface_ack_configure(role, serial);
        xdg_toplevel_destroy(top);
        xdg_surface_destroy(role);
        wl_surface_attach(surface, NULL, 0, 0);
        wl_surface_commit(surface);
        assert(wl_display_roundtrip(display) >= 0);
        configured = 0;
        role = xdg_wm_base_get_xdg_surface(wm, surface);
        xdg_surface_add_listener(role, &(struct xdg_surface_listener){configure}, NULL);
        top = xdg_surface_get_toplevel(role);
        wl_surface_commit(surface);
        while (!configured)
            assert(wl_display_dispatch(display) >= 0);
    }
    if (!strstr(argv[1], "omit-ack"))
        xdg_surface_ack_configure(role, serial);

    int h = !strcmp(argv[1], "oversize") ? 616 : 360;
    int fd = memfd_create("window", MFD_CLOEXEC);
    assert(fd >= 0 && ftruncate(fd, 640 * h * 4) == 0);
    struct wl_shm_pool *pool = wl_shm_create_pool(shm, fd, 640 * h * 4);
    close(fd);
    struct wl_buffer *buffer = wl_shm_pool_create_buffer(pool, 0, 640, h, 640 * 4, WL_SHM_FORMAT_XRGB8888);
    wl_shm_pool_destroy(pool);
    if (!strcmp(argv[1], "revise"))
        xdg_surface_set_window_geometry(role, 0, 0, 640, 616);
    if (strcmp(argv[1], "implicit"))
        xdg_surface_set_window_geometry(role, 0, 0, 640, h);
    wl_surface_attach(surface, buffer, 0, 0);
    wl_surface_damage(surface, 0, 0, 640, h);
    wl_callback_add_listener(wl_surface_frame(surface), &(struct wl_callback_listener){frame}, NULL);
    wl_surface_commit(surface);
    while (!done && wl_display_dispatch(display) >= 0) {}
    wl_display_disconnect(display);
    return !done;
}
