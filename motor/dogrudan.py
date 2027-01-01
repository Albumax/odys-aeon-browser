"""WSL: patch WebKitGTK 2.54.5 (GTK 3, Wayland): hand the page's finished GPU buffer straight to the compositor in a subsurface.
GTK 3 otherwise clears and repaints a full software window for every frame. Off with WEBKIT_DISABLE_DIRECT=1. Originals are kept as *.asil"""
import os, shutil
K = "/root/aeon/webkit/kaynak/Source/WebKit/"
def patch(name, *pairs):
    p = K + name
    if not os.path.exists(p + ".asil"): shutil.copy2(p, p + ".asil")
    t = open(p + ".asil").read()
    for a, b in pairs:
        assert t.count(a) == 1, (name, t.count(a), a[:70]); t = t.replace(a, b)
    if t != open(p).read(): open(p, "w").write(t); print("degisti", name)

D = "${WebKitGTK_DERIVED_SOURCES_DIR}/linux-dmabuf-v1"; X = "${WAYLAND_PROTOCOLS_DATADIR}/stable/linux-dmabuf/linux-dmabuf-v1.xml"
D2 = "${WebKitGTK_DERIVED_SOURCES_DIR}/viewporter"; X2 = "${WAYLAND_PROTOCOLS_DATADIR}/stable/viewporter/viewporter.xml"
rule = lambda D, X: f"""    add_custom_command(
        OUTPUT {D}-protocol.c
        DEPENDS {X}
        COMMAND ${{WAYLAND_SCANNER}} private-code {X} {D}-protocol.c
        COMMAND ${{WAYLAND_SCANNER}} client-header {X} {D}-client-protocol.h
        VERBATIM
    )

"""
patch("PlatformGTK.cmake",
 ("        ${WebKitGTK_DERIVED_SOURCES_DIR}/pointer-constraints-unstable-v1-protocol.c\n        ${WebKitGTK_DERIVED_SOURCES_DIR}/relative", f"        {D}-protocol.c\n        {D2}-protocol.c\n        ${{WebKitGTK_DERIVED_SOURCES_DIR}}/pointer-constraints-unstable-v1-protocol.c\n        ${{WebKitGTK_DERIVED_SOURCES_DIR}}/relative"),
 ("    add_custom_command(\n        OUTPUT ${WebKitGTK_DERIVED_SOURCES_DIR}/relative-pointer", rule(D, X) + rule(D2, X2) + "    add_custom_command(\n        OUTPUT ${WebKitGTK_DERIVED_SOURCES_DIR}/relative-pointer"))

patch("UIProcess/gtk/AcceleratedBackingStore.h",
 ("struct gbm_bo;\n#endif\n", "struct gbm_bo;\n#endif\n\nstruct wl_buffer;\nstruct wl_callback;\nstruct wl_subsurface;\nstruct wl_surface;\nstruct wp_viewport;\n"),
 ("    bool paint(cairo_t*, const WebCore::IntRect&);\n#endif\n    void realize();", """    bool paint(cairo_t*, const WebCore::IntRect&, bool forSnapshot);
    void hideDirect();
    void mapped();
    void updateDirectPosition();
#endif
    void realize();"""),
 ("    bool swapBuffersIfNeeded();\n", """    bool swapBuffersIfNeeded();
    bool ensureDirectSurface();
    void attachDirect();
    void updateDirectCrop();
    bool presentDirectly();
"""),
 ("        virtual ~Buffer() = default;\n", """        virtual ~Buffer();

        // Direct presentation: the same memory as a wl_buffer. The compositor may still read it after it was replaced,
        // so it goes back to the web process only when both sides are done with it.
        void createWaylandBuffer(const WebCore::DMABufBufferAttributes&);
        struct wl_buffer* waylandBuffer() const { return m_waylandBuffer; }
        const WebCore::IntSize& size() const { return m_size; }
        void setIsHeldByCompositor() { m_isHeldByCompositor = true; }
        void compositorReleased();
        void releaseWhenIdle();
"""),
 ("        RendererBufferFormat::Usage m_usage { RendererBufferFormat::Usage::Rendering };\n", """        RendererBufferFormat::Usage m_usage { RendererBufferFormat::Usage::Rendering };
        struct wl_buffer* m_waylandBuffer { nullptr };
        bool m_isHeldByCompositor { false };
        bool m_shouldReleaseWhenIdle { false };
"""),
 ("    bool m_needsFrame { false };\n", """    bool m_needsFrame { false };
    bool m_committedContentsReady { false };
    struct wl_surface* m_directSurface { nullptr };
    struct wl_subsurface* m_directSubsurface { nullptr };
    struct wl_surface* m_directParent { nullptr };
    struct wl_callback* m_directFrameCallback { nullptr };
    struct wp_viewport* m_directViewport { nullptr };
    WebCore::IntPoint m_directPosition;
"""))

STORE = r'''
#if PLATFORM(WAYLAND) && !USE(GTK4)
struct DirectPresentation {
    struct wl_subcompositor* subcompositor { nullptr };
    struct zwp_linux_dmabuf_v1* dmabuf { nullptr };
    struct wp_viewporter* viewporter { nullptr };
    struct wl_region* emptyRegion { nullptr };
    Vector<std::pair<uint32_t, uint64_t>> formats;

    bool supports(uint32_t fourcc, uint64_t modifier) const { return formats.contains(std::pair<uint32_t, uint64_t> { fourcc, modifier }); }
};

static const DirectPresentation* directPresentation()
{
    static DirectPresentation direct;
    static bool available;
    static std::once_flag onceFlag;
    std::call_once(onceFlag, [] {
        const char* disable = getenv("WEBKIT_DISABLE_DIRECT");
        auto* gdkDisplay = gdk_display_get_default();
        if ((disable && *disable && *disable != '0') || !GDK_IS_WAYLAND_DISPLAY(gdkDisplay))
            return;

        static const struct zwp_linux_dmabuf_v1_listener dmabufListener = {
            [](void*, struct zwp_linux_dmabuf_v1*, uint32_t) { },
            [](void*, struct zwp_linux_dmabuf_v1*, uint32_t format, uint32_t high, uint32_t low) {
                direct.formats.append({ format, (static_cast<uint64_t>(high) << 32) | low });
            }
        };
        static const struct wl_registry_listener registryListener = {
            [](void*, struct wl_registry* registry, uint32_t name, const char* interface, uint32_t version) {
                if (!g_strcmp0(interface, "wl_subcompositor"))
                    direct.subcompositor = static_cast<struct wl_subcompositor*>(wl_registry_bind(registry, name, &wl_subcompositor_interface, 1));
                else if (!g_strcmp0(interface, "wp_viewporter"))
                    direct.viewporter = static_cast<struct wp_viewporter*>(wl_registry_bind(registry, name, &wp_viewporter_interface, 1));
                else if (!g_strcmp0(interface, "zwp_linux_dmabuf_v1") && version >= 3) {
                    direct.dmabuf = static_cast<struct zwp_linux_dmabuf_v1*>(wl_registry_bind(registry, name, &zwp_linux_dmabuf_v1_interface, 3));
                    zwp_linux_dmabuf_v1_add_listener(direct.dmabuf, &dmabufListener, nullptr);
                }
            },
            [](void*, struct wl_registry*, uint32_t) { }
        };

        // A queue of its own, so that waiting here does not dispatch GTK's events.
        auto* display = gdk_wayland_display_get_wl_display(gdkDisplay);
        auto* queue = wl_display_create_queue(display);
        auto* wrapper = static_cast<struct wl_display*>(wl_proxy_create_wrapper(display));
        wl_proxy_set_queue(reinterpret_cast<struct wl_proxy*>(wrapper), queue);
        auto* registry = wl_display_get_registry(wrapper);
        wl_proxy_wrapper_destroy(wrapper);
        wl_registry_add_listener(registry, &registryListener, nullptr);
        wl_display_roundtrip_queue(display, queue);
        wl_display_roundtrip_queue(display, queue);
        wl_registry_destroy(registry);
        if (direct.subcompositor)
            wl_proxy_set_queue(reinterpret_cast<struct wl_proxy*>(direct.subcompositor), nullptr);
        if (direct.viewporter)
            wl_proxy_set_queue(reinterpret_cast<struct wl_proxy*>(direct.viewporter), nullptr);
        if (direct.dmabuf)
            wl_proxy_set_queue(reinterpret_cast<struct wl_proxy*>(direct.dmabuf), nullptr);
        wl_event_queue_destroy(queue);

        if (!direct.subcompositor || !direct.dmabuf || !direct.viewporter || direct.formats.isEmpty())
            return;
        direct.emptyRegion = wl_compositor_create_region(gdk_wayland_display_get_wl_compositor(gdkDisplay));
        available = true;

        // A popover is a subsurface and appears only with its window's next commit. GTK 3 does not ask for one, so in a
        // window that is not being redrawn anyway menus sometimes stay invisible.
        g_signal_add_emission_hook(g_signal_lookup("map", GTK_TYPE_WIDGET), 0, [](GSignalInvocationHint*, guint, const GValue* values, gpointer) -> gboolean {
            auto* widget = GTK_WIDGET(g_value_get_object(values));
            if (GTK_IS_POPOVER(widget)) {
                for (unsigned delay : { 40, 200 }) {
                    g_timeout_add_full(G_PRIORITY_DEFAULT, delay, [](gpointer data) -> gboolean {
                        gtk_widget_queue_draw(GTK_WIDGET(data));
                        return G_SOURCE_REMOVE;
                    }, g_object_ref(gtk_widget_get_toplevel(widget)), g_object_unref);
                }
            }
            return TRUE;
        }, nullptr, nullptr);
    });
    return available ? &direct : nullptr;
}

AcceleratedBackingStore::Buffer::~Buffer()
{
    if (m_waylandBuffer)
        wl_buffer_destroy(m_waylandBuffer);
}

void AcceleratedBackingStore::Buffer::createWaylandBuffer(const DMABufBufferAttributes& attributes)
{
    auto* direct = directPresentation();
    // An unsupported format would be a protocol error, which ends the whole program.
    if (!direct || m_waylandBuffer || attributes.fds.isEmpty() || !direct->supports(attributes.fourcc.value, attributes.modifier))
        return;

    auto* params = zwp_linux_dmabuf_v1_create_params(direct->dmabuf);
    for (unsigned i = 0; i < attributes.fds.size(); ++i)
        zwp_linux_buffer_params_v1_add(params, attributes.fds[i].value(), i, attributes.offsets[i], attributes.strides[i], attributes.modifier >> 32, attributes.modifier & 0xffffffff);
    m_waylandBuffer = zwp_linux_buffer_params_v1_create_immed(params, m_size.width(), m_size.height(), attributes.fourcc.value, 0);
    zwp_linux_buffer_params_v1_destroy(params);

    static const struct wl_buffer_listener listener = {
        [](void* data, struct wl_buffer*) {
            RefPtr buffer = static_cast<Buffer*>(data);
            buffer->compositorReleased();
        }
    };
    wl_buffer_add_listener(m_waylandBuffer, &listener, this);
}

void AcceleratedBackingStore::Buffer::compositorReleased()
{
    m_isHeldByCompositor = false;
    if (std::exchange(m_shouldReleaseWhenIdle, false))
        release();
}

void AcceleratedBackingStore::Buffer::releaseWhenIdle()
{
    if (m_isHeldByCompositor)
        m_shouldReleaseWhenIdle = true;
    else
        release();
}

bool AcceleratedBackingStore::ensureDirectSurface()
{
    auto* direct = directPresentation();
    RefPtr webPage = m_webPage.get();
    if (!direct || !webPage)
        return false;

    auto* window = gtk_widget_get_window(webPage->viewWidget());
    auto* toplevel = window ? gdk_window_get_toplevel(window) : nullptr;
    auto* parent = toplevel && GDK_IS_WAYLAND_WINDOW(toplevel) ? gdk_wayland_window_get_wl_surface(toplevel) : nullptr;
    if (!parent)
        return false;

    if (m_directSurface && m_directParent == parent)
        return true;

    hideDirect();
    m_directParent = parent;
    m_directSurface = wl_compositor_create_surface(gdk_wayland_display_get_wl_compositor(gdk_window_get_display(window)));
    m_directViewport = wp_viewporter_get_viewport(direct->viewporter, m_directSurface);
    m_directSubsurface = wl_subcompositor_get_subsurface(direct->subcompositor, m_directSurface, parent);
    wl_subsurface_place_above(m_directSubsurface, parent); // Below popovers, which are subsurfaces too.
    wl_subsurface_set_desync(m_directSubsurface);
    wl_surface_set_input_region(m_directSurface, direct->emptyRegion);
    wl_surface_set_buffer_transform(m_directSurface, WL_OUTPUT_TRANSFORM_FLIPPED_180); // GL's first row is the bottom one.
    m_directPosition = { };
    updateDirectPosition();
    gtk_widget_queue_draw(webPage->viewWidget()); // The subsurface appears with the parent's next commit.
    return true;
}

void AcceleratedBackingStore::updateDirectPosition()
{
    RefPtr webPage = m_webPage.get();
    if (!m_directSubsurface || !webPage)
        return;

    IntPoint position;
    for (auto* window = gtk_widget_get_window(webPage->viewWidget()); window && gdk_window_get_window_type(window) == GDK_WINDOW_CHILD; window = gdk_window_get_parent(window)) {
        int x, y;
        gdk_window_get_position(window, &x, &y);
        position.move(x, y);
    }
    if (position == m_directPosition)
        return;
    m_directPosition = position;
    wl_subsurface_set_position(m_directSubsurface, position.x(), position.y());
    if (m_committedBuffer && m_committedBuffer->waylandBuffer()) {
        updateDirectCrop();
        wl_surface_commit(m_directSurface);
    }
    gtk_widget_queue_draw(webPage->viewWidget());
}

// A window that is covered completely (fullscreen) gets no frame callbacks from the compositor, and GTK would stop its
// layout: the page kept its old size. So when the page starts at the window's corner its last row is left to the window.
void AcceleratedBackingStore::updateDirectCrop()
{
    int scale = std::max(1, static_cast<int>(m_committedBuffer->deviceScaleFactor()));
    int width = m_committedBuffer->size().width() / scale;
    int height = m_committedBuffer->size().height() / scale;
    if (m_directPosition.isZero() && height > 1) {
        wp_viewport_set_source(m_directViewport, 0, 0, wl_fixed_from_int(width), wl_fixed_from_int(height - 1));
        wp_viewport_set_destination(m_directViewport, width, height - 1);
    } else {
        wp_viewport_set_source(m_directViewport, wl_fixed_from_int(-1), wl_fixed_from_int(-1), wl_fixed_from_int(-1), wl_fixed_from_int(-1));
        wp_viewport_set_destination(m_directViewport, -1, -1);
    }
}

void AcceleratedBackingStore::attachDirect()
{
    static const struct wl_callback_listener listener = {
        [](void* data, struct wl_callback* callback, uint32_t) {
            auto& store = *static_cast<AcceleratedBackingStore*>(data);
            wl_callback_destroy(callback);
            store.m_directFrameCallback = nullptr;
            store.frameDone();
            if (store.m_pendingBuffer && store.m_webPage && !store.presentDirectly())
                gtk_widget_queue_draw(store.m_webPage->viewWidget());
        }
    };

    auto& buffer = *m_committedBuffer;
    int scale = std::max(1, static_cast<int>(buffer.deviceScaleFactor()));
    wl_surface_set_buffer_scale(m_directSurface, scale);
    const auto& background = m_webPage->backgroundColor();
    if (!background || background->isOpaque()) {
        auto* region = wl_compositor_create_region(gdk_wayland_display_get_wl_compositor(gdk_display_get_default()));
        wl_region_add(region, 0, 0, buffer.size().width() / scale, buffer.size().height() / scale);
        wl_surface_set_opaque_region(m_directSurface, region);
        wl_region_destroy(region);
    } else
        wl_surface_set_opaque_region(m_directSurface, nullptr);

    updateDirectCrop();
    wl_surface_attach(m_directSurface, buffer.waylandBuffer(), 0, 0);
    wl_surface_damage(m_directSurface, 0, 0, buffer.size().width(), buffer.size().height()); // GTK 3 binds version 3: no damage_buffer.
    buffer.setIsHeldByCompositor();
    UNUSED_PARAM(listener);
    if (m_directFrameCallback)
        wl_callback_add_listener(m_directFrameCallback, &listener, this);
    wl_surface_commit(m_directSurface);
}

bool AcceleratedBackingStore::presentDirectly()
{
    RefPtr webPage = m_webPage.get();
    if (!webPage || !m_pendingBuffer || m_fenceMonitor.hasFileDescriptor() || !m_pendingBuffer->waylandBuffer() || m_directFrameCallback)
        return false;
    if (!webkitWebViewBaseCanPresentDirectly(WEBKIT_WEB_VIEW_BASE(webPage->viewWidget())) || !ensureDirectSurface())
        return false;

    m_pendingDamageRects = { };
    RefPtr previous = std::exchange(m_committedBuffer, std::exchange(m_pendingBuffer, nullptr));
    m_committedContentsReady = false;
    updateDirectPosition();
    m_directFrameCallback = wl_surface_frame(m_directSurface);
    attachDirect();
    if (previous && previous != m_committedBuffer)
        previous->releaseWhenIdle();
    webkitWebViewBaseDidPresentDirectly(WEBKIT_WEB_VIEW_BASE(webPage->viewWidget()));
    return true;
}

void AcceleratedBackingStore::hideDirect()
{
    if (!m_directSurface)
        return;

    bool wasWaiting = !!m_directFrameCallback;
    g_clear_pointer(&m_directFrameCallback, wl_callback_destroy);
    g_clear_pointer(&m_directViewport, wp_viewport_destroy);
    g_clear_pointer(&m_directSubsurface, wl_subsurface_destroy);
    g_clear_pointer(&m_directSurface, wl_surface_destroy);
    m_directParent = nullptr;
    if (wasWaiting)
        frameDone();
}

void AcceleratedBackingStore::mapped()
{
    // Coming back after the window or tab was hidden: show the last frame again.
    RefPtr webPage = m_webPage.get();
    if (!webPage || presentDirectly() || m_directSurface || !m_committedBuffer || !m_committedBuffer->waylandBuffer())
        return;
    if (webkitWebViewBaseCanPresentDirectly(WEBKIT_WEB_VIEW_BASE(webPage->viewWidget())) && ensureDirectSurface())
        attachDirect();
}
#else
AcceleratedBackingStore::Buffer::~Buffer() = default;
void AcceleratedBackingStore::Buffer::createWaylandBuffer(const DMABufBufferAttributes&) { }
void AcceleratedBackingStore::Buffer::compositorReleased() { }
void AcceleratedBackingStore::Buffer::releaseWhenIdle() { release(); }
bool AcceleratedBackingStore::presentDirectly() { return false; }
#if !USE(GTK4)
void AcceleratedBackingStore::updateDirectPosition() { }
void AcceleratedBackingStore::hideDirect() { }
void AcceleratedBackingStore::mapped() { }
#endif
#endif
'''
OLDADD = "    if (RefPtr buffer = BufferEGLImage::create(*webPage, id, m_surfaceID, size, usage, WTF::move(dmaBufAttributes)))\n        m_buffers.add(id, WTF::move(buffer));\n"
patch("UIProcess/gtk/AcceleratedBackingStore.cpp",
 ('#include "WebPageProxy.h"\n', '#include "WebKitWebViewBasePrivate.h"\n#include "WebPageProxy.h"\n'),
 ("#include <wtf/glib/WTFGType.h>\n", """#include <wtf/glib/WTFGType.h>

#if PLATFORM(WAYLAND) && !USE(GTK4)
#include "linux-dmabuf-v1-client-protocol.h"
#include "viewporter-client-protocol.h"
#include <gdk/gdkwayland.h>
#endif
"""),
 ("        if (m_webPage)\n            gtk_widget_queue_draw(", "        if (m_webPage && !presentDirectly())\n            gtk_widget_queue_draw("),
 ("AcceleratedBackingStore::~AcceleratedBackingStore()\n{\n", "AcceleratedBackingStore::~AcceleratedBackingStore()\n{\n#if !USE(GTK4)\n    hideDirect();\n#endif\n"),
 ("float AcceleratedBackingStore::Buffer::deviceScaleFactor() const\n", STORE.lstrip("\n") + "\nfloat AcceleratedBackingStore::Buffer::deviceScaleFactor() const\n"),
 (OLDADD, """    if (RefPtr buffer = BufferEGLImage::create(*webPage, id, m_surfaceID, size, usage, WTF::move(dmaBufAttributes))) {
        buffer->createWaylandBuffer(static_cast<BufferEGLImage&>(*buffer).attributes());
        m_buffers.add(id, WTF::move(buffer));
    }
"""),
 ("    if (buffer->type() == Buffer::Type::EglImage)\n        ensureGLContext();\n#endif\n", "    if (buffer->type() == Buffer::Type::EglImage && !(buffer->waylandBuffer() && webkitWebViewBaseCanPresentDirectly(WEBKIT_WEB_VIEW_BASE(m_webPage->viewWidget()))))\n        ensureGLContext();\n#endif\n"),
 ("void AcceleratedBackingStore::unrealize()\n{\n", "void AcceleratedBackingStore::unrealize()\n{\n#if !USE(GTK4)\n    hideDirect();\n#endif\n"),
 ("        m_needsFrame = true;\n        buffer->release();\n", "        m_needsFrame = true;\n        buffer->releaseWhenIdle();\n"),
 ("    if (m_surfaceID) {\n        if (m_pendingBuffer) {\n", """    if (m_surfaceID) {
#if PLATFORM(WAYLAND) && !USE(GTK4)
        if (m_directFrameCallback) {
            g_clear_pointer(&m_directFrameCallback, wl_callback_destroy);
            frameDone();
        }
#endif
        if (m_pendingBuffer) {
"""),
 ("    if (m_committedBuffer)\n        m_committedBuffer->release();\n\n    m_committedBuffer = WTF::move(m_pendingBuffer);\n", "    if (m_committedBuffer)\n        m_committedBuffer->releaseWhenIdle();\n\n    m_committedBuffer = WTF::move(m_pendingBuffer);\n    m_committedContentsReady = true;\n"),
 ("""bool AcceleratedBackingStore::paint(cairo_t* cr, const IntRect& clipRect)
{
    bool didSwapBuffers = swapBuffersIfNeeded();
    if (!m_committedBuffer)
        return false;
""", """bool AcceleratedBackingStore::paint(cairo_t* cr, const IntRect& clipRect, bool forSnapshot)
{
    RefPtr webPage = m_webPage.get();
    if (webPage && !webkitWebViewBaseCanPresentDirectly(WEBKIT_WEB_VIEW_BASE(webPage->viewWidget())))
        hideDirect();
    if (m_pendingBuffer && !m_pendingBuffer->waylandBuffer())
        hideDirect(); // Shared memory: GTK has to paint it.
    // While a direct frame waits for the compositor, the next one stays pending.
    bool didSwapBuffers = !presentDirectly() && !m_directSurface && swapBuffersIfNeeded();
    if (!m_committedBuffer)
        return false;

    if (m_directSurface && !forSnapshot) {
        // The page covers this area, except perhaps the last row.
        cairo_set_source_rgb(cr, 0, 0, 0);
        cairo_paint(cr);
        return false;
    }

    if (!m_committedContentsReady) {
        if (m_committedBuffer->type() == Buffer::Type::EglImage) {
            ensureGLContext();
            gdk_gl_context_make_current(m_gdkGLContext.get());
        }
        m_committedBuffer->didUpdateContents(nullptr, { });
        m_committedContentsReady = true;
    }
"""))
h = K + "UIProcess/gtk/AcceleratedBackingStore.h"; t = open(h).read()
a = "        static RefPtr<Buffer> create(WebPageProxy&, RendererBufferIdentifier, uint64_t surfaceID, const WebCore::IntSize&, RendererBufferFormat::Usage, WebCore::DMABufBufferAttributes&&);\n        ~BufferEGLImage();\n"
if "attributes() const" not in t: assert t.count(a) == 1; open(h, "w").write(t.replace(a, a + "        const WebCore::DMABufBufferAttributes& attributes() const { return m_dmaBufAttributes; }\n"))

patch("UIProcess/API/gtk/WebKitWebViewBasePrivate.h",
 ("WebKit::WebPageProxy* webkitWebViewBaseGetPage(WebKitWebViewBase*);\n", "WebKit::WebPageProxy* webkitWebViewBaseGetPage(WebKitWebViewBase*);\nbool webkitWebViewBaseCanPresentDirectly(WebKitWebViewBase*);\nvoid webkitWebViewBaseDidPresentDirectly(WebKitWebViewBase*);\n"))
patch("UIProcess/API/gtk/WebKitWebViewBase.cpp",
 ("    bool isBlank;\n", "    bool isBlank;\n    bool isTakingSnapshot { false };\n"),
 ("static void webkitWebViewBaseDispose(GObject* gobject)\n", """// The page may cover the widget's area by itself unless GTK has to draw something over or instead of it.
bool webkitWebViewBaseCanPresentDirectly(WebKitWebViewBase* webViewBase)
{
#if USE(GTK4)
    return false;
#else
    auto* priv = webViewBase->priv;
    return gtk_widget_get_mapped(GTK_WIDGET(webViewBase)) && !priv->isBlank && !priv->dialog && !priv->inspectorView && priv->children.isEmpty()
        && !priv->pageProxy->isShowingNavigationGestureSnapshot();
#endif
}

void webkitWebViewBaseDidPresentDirectly(WebKitWebViewBase* webViewBase)
{
    webkitWebViewBaseNextPresentationUpdateFrame(webViewBase);
}

static void webkitWebViewBaseDispose(GObject* gobject)
"""),
 ("acceleratedBackingStore->paint(cr, clipRect);\n", "acceleratedBackingStore->paint(cr, clipRect, webViewBase->priv->isTakingSnapshot);\n"),
 ("        ASSERT(webViewBase->priv->acceleratedBackingStore);\n        notifyNextPresentationUpdate = webViewBase->priv->acceleratedBackingStore->paint", "        ASSERT(webViewBase->priv->acceleratedBackingStore);\n        notifyNextPresentationUpdate = webViewBase->priv->acceleratedBackingStore->paint") if 0 else
 ("    bool notifyNextPresentationUpdate = false;\n    if (!webViewBase->priv->isBlank) {\n        bool showing", "    bool notifyNextPresentationUpdate = false;\n    if (webViewBase->priv->isBlank && webViewBase->priv->acceleratedBackingStore)\n        webViewBase->priv->acceleratedBackingStore->hideDirect();\n    if (!webViewBase->priv->isBlank) {\n        bool showing"),
 ("    webkitWebViewBaseDraw(GTK_WIDGET(webkitWebViewBase), cr.get());\n", "    webkitWebViewBase->priv->isTakingSnapshot = true;\n    webkitWebViewBaseDraw(GTK_WIDGET(webkitWebViewBase), cr.get());\n    webkitWebViewBase->priv->isTakingSnapshot = false;\n"),
 ("            webkitWebViewBaseSetSize(webViewBase, size);\n    }\n\n    webkitWebViewBaseUpdateVisibility(webViewBase);\n", "            webkitWebViewBaseSetSize(webViewBase, size);\n    }\n\n    webkitWebViewBaseUpdateVisibility(webViewBase);\n#if !USE(GTK4)\n    if (priv->acceleratedBackingStore)\n        priv->acceleratedBackingStore->mapped();\n#endif\n"),
 ("    webkitWebViewBaseUpdateVisibility(WEBKIT_WEB_VIEW_BASE(widget));\n}\n\nstatic bool shouldForwardKeyEvent", "    webkitWebViewBaseUpdateVisibility(WEBKIT_WEB_VIEW_BASE(widget));\n#if !USE(GTK4)\n    if (auto& store = WEBKIT_WEB_VIEW_BASE(widget)->priv->acceleratedBackingStore)\n        store->hideDirect();\n#endif\n}\n\nstatic bool shouldForwardKeyEvent") if 0 else
 ("    GTK_WIDGET_CLASS(webkit_web_view_base_parent_class)->unmap(widget);\n", "    GTK_WIDGET_CLASS(webkit_web_view_base_parent_class)->unmap(widget);\n#if !USE(GTK4)\n    if (auto& store = WEBKIT_WEB_VIEW_BASE(widget)->priv->acceleratedBackingStore)\n        store->hideDirect();\n#endif\n"),
 ("    webkitWebViewBaseSetSize(webViewBase, viewRect.size());\n}\n", "    webkitWebViewBaseSetSize(webViewBase, viewRect.size());\n#if !USE(GTK4)\n    if (priv->acceleratedBackingStore)\n        priv->acceleratedBackingStore->updateDirectPosition();\n#endif\n}\n"))

# Hand the decoder's NV12 buffers straight to WebKit. Without the filter glupload also offers YUYV and the decoder takes that:
# its post-processor then squeezes the 368 stored rows into 360 (striped bottom of every 360p/1080p video) and the GPU converts once more.
K = "/root/aeon/webkit/kaynak/Source/WebCore/"
patch("platform/graphics/gstreamer/GLVideoSinkGStreamer.cpp",
 ("""        sinkPad = adoptGRef(gst_element_get_static_pad(upload, "sink"));

        GstElement* imxVideoConvert""", """        sinkPad = adoptGRef(gst_element_get_static_pad(upload, "sink"));
#if USE(GBM)
        if (!s_isDMABufDisabled && g_getenv("WEBKIT_GST_DMABUF_FORMATS")) {
            auto filter = makeGStreamerElement("capsfilter"_s);
            RELEASE_ASSERT(filter);
            GRefPtr filterCaps = buildDMABufCaps();
            gst_caps_append(filterCaps.get(), gst_caps_new_empty_simple("video/x-raw"));
            g_object_set(filter, "caps", filterCaps.get(), nullptr);
            gst_bin_add(GST_BIN_CAST(sink), filter);
            gst_element_link(filter, upload);
            sinkPad = adoptGRef(gst_element_get_static_pad(filter, "sink"));
        }
#endif

        GstElement* imxVideoConvert"""))
patch("platform/graphics/gstreamer/VideoFrameGStreamer.cpp")
patch("platform/graphics/texmap/coordinated/CoordinatedPlatformLayerBufferDMABuf.h")
patch("platform/graphics/texmap/coordinated/CoordinatedPlatformLayerBufferDMABuf.cpp")
patch("platform/graphics/texmap/TextureMapperShaderProgram.cpp")
# Ordinary (BT.709) video: no per-pixel conversion between two almost equal brightness curves (two pow() per colour on the Mali-400; other
# browsers skip it as well).
patch("platform/graphics/texmap/coordinated/CoordinatedPlatformLayerBufferYUV.cpp",
 ("            return SkColorSpace::MakeRGB(SkNamedTransferFn::kRec709, SkNamedGamut::kSRGB);", "            return SkColorSpace::MakeSRGB();"),
 # video uses the brightness range 16-235, as this file's other drawing path assumes; "Full" made every picture pale (white 230 instead of 251)
 ("kRec709_Full_SkYUVColorSpace", "kRec709_Limited_SkYUVColorSpace"), ("kBT2020_8bit_Full_SkYUVColorSpace", "kBT2020_8bit_Limited_SkYUVColorSpace"), ("kSMPTE240_Full_SkYUVColorSpace", "kSMPTE240_Limited_SkYUVColorSpace"))
# When an opaque video (or plain colour) covers the whole target, nothing that is painted before it can be seen: skip that part of the page.
# Only through ancestors without any effect (opacity, filter, mask, blend, 3D, replica, narrower clip). Layers after it (buttons, subtitles)
# are painted as always. WEBKIT_DISABLE_OCCLUSION=1 switches it off.
patch("platform/graphics/skia/SkiaCompositingLayer.h",
 ("        SkiaCompositingLayerImageSetBatch imageSetBatch;\n", """        SkiaCompositingLayerImageSetBatch imageSetBatch;
        // From the root to the layer that hides everything painted before it; emptied when that layer is reached.
        Vector<const SkiaCompositingLayer*> occluderPath;
"""),
 ("    Ref<SkiaCompositingLayer> backdropRoot();\n", """    Ref<SkiaCompositingLayer> backdropRoot();
    void findOccluder(const SkCanvas&, Vector<const SkiaCompositingLayer*>& currentPath, Vector<const SkiaCompositingLayer*>& result, sk_sp<SkImage>&);
"""),
 ("    Color m_contentsSolidColor;\n", "    Color m_contentsSolidColor;\n    sk_sp<SkImage> m_occluderImage;\n"))
patch("platform/graphics/skia/SkiaCompositingLayer.cpp",
 ('#include "CoordinatedPlatformLayerBufferHolePunch.h"\n', '#include "CoordinatedPlatformLayerBufferHolePunch.h"\n#include "CoordinatedPlatformLayerBufferVideo.h"\n'),
 ("bool SkiaCompositingLayer::paint(SkCanvas& canvas, std::optional<Damage>& frameDamage", """void SkiaCompositingLayer::findOccluder(const SkCanvas& canvas, Vector<const SkiaCompositingLayer*>& currentPath, Vector<const SkiaCompositingLayer*>& result, sk_sp<SkImage>& resultImage)
{
    if (!isVisible() || opacity() != 1 || m_mask || m_replica || m_replicatedLayer || m_blendMode || m_shouldBlend || m_backdrop.filter || filter())
        return;
    // A 3D wrapper without content of its own around a single flat child paints just that child.
    if (m_preserves3D && (hasVisualContent() || m_children.size() != 1 || m_children[0]->m_preserves3D))
        return;

    const auto matrix = (canvas.getLocalToDevice() * SkM44(m_transforms.combined)).asM33();
    const bool isPlain = !matrix.hasPerspective() && matrix.rectStaysRect();
    const auto coversTarget = [&](const FloatRect& rect) {
        const auto size = canvas.getBaseLayerSize();
        return isPlain && matrix.mapRect(SkRect(rect)).makeOutset(0.01f, 0.01f).contains(SkRect::MakeIWH(size.width(), size.height()));
    };

    currentPath.append(this);
    auto removeFromPath = makeScopeExit([&] { currentPath.removeLast(); });

    if (hasVisiblePaintableContent() && paintsContentsRect() && coversTarget(m_contentsRect)) {
        if (m_contentsSolidColor.isValid() && m_contentsSolidColor.isVisible()) {
            if (m_contentsSolidColor.isOpaque()) {
                result = currentPath;
                resultImage = nullptr;
            }
        } else if (m_contentsBuffer && is<CoordinatedPlatformLayerBufferVideo>(*m_contentsBuffer) && m_contentsBuffer->flags().isEmpty()
            && !m_contentsClippingRect.hasNonZeroRadii() && coversTarget(m_contentsClippingRect.rect())) {
            if (auto image = m_contentsBuffer->skiaImage()) {
                result = currentPath;
                resultImage = WTF::move(image);
            }
        }
    }

    if (m_masksToBounds && !m_preserves3D) {
        FloatRect bounds = m_rect;
        bounds.moveBy(m_boundsOrigin);
        if (!coversTarget(bounds) || !coversTarget(m_rect))
            return;
    }
    if (m_contentsRectClipsDescendants && !m_preserves3D && (m_contentsClippingRect.hasNonZeroRadii() || !coversTarget(m_contentsClippingRect.rect())))
        return;

    for (auto& child : m_children)
        child->findOccluder(canvas, currentPath, result, resultImage);
}

bool SkiaCompositingLayer::paint(SkCanvas& canvas, std::optional<Damage>& frameDamage"""),
 ("        context.compositingDamageRegion = WTF::move(damageRegion);\n", """        context.compositingDamageRegion = WTF::move(damageRegion);

        static const bool occlusionDisabled = getenv("WEBKIT_DISABLE_OCCLUSION");
        if (!occlusionDisabled) {
            Vector<const SkiaCompositingLayer*> currentPath;
            sk_sp<SkImage> image;
            findOccluder(canvas, currentPath, context.occluderPath, image);
            if (!context.occluderPath.isEmpty())
                const_cast<SkiaCompositingLayer*>(context.occluderPath.last())->m_occluderImage = WTF::move(image);
        }
"""),
 ("        recursivePaint(canvas, context);\n        context.imageSetBatch.flushIfNeeded(canvas);", """        const auto* occluder = context.occluderPath.isEmpty() ? nullptr : context.occluderPath.last();
        recursivePaint(canvas, context);
        if (occluder)
            const_cast<SkiaCompositingLayer*>(occluder)->m_occluderImage = nullptr;
        if (!context.occluderPath.isEmpty()) { // Never reached: nothing was painted, so paint everything.
            context.occluderPath.clear();
            recursivePaint(canvas, context);
        }
        context.imageSetBatch.flushIfNeeded(canvas);"""),
 ("    if (!hasVisiblePaintableContent())\n        return;\n\n    paintContents(canvas, context);", """    if (!context.occluderPath.isEmpty()) {
        if (context.occluderPath.last() != this)
            return;
        context.occluderPath.clear();
    }

    if (!hasVisiblePaintableContent())
        return;

    paintContents(canvas, context);"""),
 ("                image = m_contentsBuffer->skiaImage();", "                image = m_occluderImage ? std::exchange(m_occluderImage, nullptr) : m_contentsBuffer->skiaImage();"),
 ("    if (context.skipAfterBackdrop)\n        return;\n    if (!isVisible())\n        return;\n\n    SetForScope scopedOpacity", """    if (context.skipAfterBackdrop)
        return;
    if (!isVisible())
        return;
    if (!context.occluderPath.isEmpty() && !context.occluderPath.contains(this))
        return;

    SetForScope scopedOpacity"""))
# Page animations alone (loading spinners, ...) are drawn about 30 times a second, not 60: on two slow cores they took the time
# the page's own code needs. Video, scrolling and page changes are never delayed. WEBKIT_ANIMATION_INTERVAL_MS=0 turns it off.
patch("../WebKit/WebProcess/WebPage/CoordinatedGraphics/ThreadedCompositor.h",
 ("    RunLoop::Timer m_renderTimer;\n", "    RunLoop::Timer m_renderTimer;\n    MonotonicTime m_lastRenderTime;\n    bool m_renderTimerDelayed { false };\n"))
patch("../WebKit/WebProcess/WebPage/CoordinatedGraphics/ThreadedCompositor.cpp",
 ("""        if (!m_renderTimer.isActive())
            m_renderTimer.startOneShot(0_s);
""", """        static const Seconds animationInterval = [] {
            const char* value = getenv("WEBKIT_ANIMATION_INTERVAL_MS");
            return Seconds::fromMilliseconds(value ? atoi(value) : 25);
        }();
        Seconds delay;
        if (m_state.reasons.containsOnly({ CompositionReason::Animation }))
            delay = std::max(0_s, m_lastRenderTime + animationInterval - MonotonicTime::now());
        if (!m_renderTimer.isActive() || (m_renderTimerDelayed && !delay)) {
            m_renderTimerDelayed = !!delay;
            m_renderTimer.startOneShot(delay);
        }
"""),
 ("""        if (!m_state.isRenderTimerActive && !m_suspendedCount.load())
            startRenderTimer();
        break;
    case State::InProgress:""", """        if (!m_state.isRenderTimerActive && !m_suspendedCount.load())
            startRenderTimer();
        else if (m_state.isRenderTimerActive && !m_state.reasons.containsOnly({ CompositionReason::Animation }))
            updateRenderTimer();
        break;
    case State::InProgress:"""),
 ("#include <wtf/SetForScope.h>\n", "#include <sys/resource.h>\n#include <wtf/SetForScope.h>\n"),
 ("    m_workQueue->dispatchSync([this] {\n        // GLNativeWindowType", "    m_workQueue->dispatchSync([this] {\n        setpriority(PRIO_PROCESS, 0, -10); // this thread only; see WebProcessMain\n        // GLNativeWindowType"),
 ("""    m_surface->willRenderFrame(viewportSize);
""", """    m_lastRenderTime = MonotonicTime::now();
    m_surface->willRenderFrame(viewportSize);
"""))
# Drawing and video threads go before the page's own code (needs LimitNICE=-10 in aeon-labwc.service, else nothing happens): while a
# site loads both cores are full, and the video waited in the queue behind the scripts.
patch("../WebKit/WebProcess/gtk/WebProcessMainGtk.cpp",
 ("#include <libintl.h>\n", "#include <libintl.h>\n#include <sys/resource.h>\n"),
 ("int WebProcessMain(int argc, char** argv)\n{\n", "int WebProcessMain(int argc, char** argv)\n{\n    setpriority(PRIO_PROCESS, 0, 0); // the window process runs at -10; page code must not\n"))
patch("platform/graphics/gstreamer/MediaPlayerPrivateGStreamer.cpp",
 ("#include <gst/video/gstvideometa.h>\n", "#include <gst/video/gstvideometa.h>\n#include <sys/resource.h>\n"),
 ("""    g_signal_connect_swapped(bus.get(), "sync-message::need-context",""", """    // Sent by every streaming thread itself when it starts.
    g_signal_connect(bus.get(), "sync-message::stream-status", G_CALLBACK(+[](GstBus*, GstMessage* message, gpointer) {
        GstStreamStatusType type;
        gst_message_parse_stream_status(message, &type, nullptr);
        if (type == GST_STREAM_STATUS_TYPE_ENTER)
            setpriority(PRIO_PROCESS, 0, -10);
    }), nullptr);

    g_signal_connect_swapped(bus.get(), "sync-message::need-context","""))
# Google search: to an iPhone it sends a page whose scripts kept the processor busy for 10 s (a tap waited up to 3 s); Firefox on Android
# gets the same results, with AI answer and pictures, in 1 s. Only while the mobile identity is on. WEBKIT_HEAVY_GOOGLE=1 turns it off.
patch("../WebKit/WebProcess/WebPage/glib/WebPageGLib.cpp",
 ("""    if (url.isNull() || !m_page->settings().needsSiteSpecificQuirks())
        return String();
""", """    if (m_userAgent.contains("iPhone"_s) && url.protocolIs("https"_s) && url.host().startsWith("www.google."_s)
        && (url.path() == "/"_s || url.path() == "/search"_s || url.path() == "/webhp"_s) && !getenv("WEBKIT_HEAVY_GOOGLE"))
        return "Mozilla/5.0 (Android 15; Mobile; rv:146.0) Gecko/146.0 Firefox/146.0"_s;

    if (url.isNull() || !m_page->settings().needsSiteSpecificQuirks())
        return String();
"""))
# Fonts: the engine sorted all 431 font files again for every lang="" value on a page (Wikipedia links to 300 languages: 3 s before the
# first picture) and asked fontconfig again for every size of a font. Off: WEBKIT_SLOW_FONTS=1.
patch("platform/graphics/skia/SkiaSystemFallbackFontCache.cpp",
 ("""    auto& fontSetCache = m_cache.ensure(locale.isNull() ? emptyString() : locale, [&] {
        return FontSetCache::create(locale);
    }).iterator->value;
""", """    // The language only decides between fonts where the same character looks different; elsewhere one sorted list serves all.
    static const bool everyLocale = getenv("WEBKIT_SLOW_FONTS");
    auto language = locale.left(locale.find('-')).convertToASCIILowercase();
    bool matters = everyLocale || language == "und"_s || language == "zh"_s || language == "ja"_s || language == "ko"_s || language == "yue"_s || language == "wuu"_s
        || language == "nan"_s || language == "hak"_s || language == "gan"_s || language == "lzh"_s || language == "ur"_s || language == "ks"_s;
    String key = matters && !locale.isEmpty() ? locale : emptyString();
    auto& fontSetCache = m_cache.ensure(key, [&] {
        return FontSetCache::create(key.isEmpty() ? String() : key);
    }).iterator->value;
"""))
patch("platform/graphics/skia/FontCacheSkia.cpp",
 ("    auto typeface = fontManager().matchFamilyStyle(familyName.utf8().data(), skFontStyle);\n", """    // One FontCache per thread, so this is per thread too. Sizes share the typeface; families that do not exist are remembered as well.
    static const bool noMemory = getenv("WEBKIT_SLOW_FONTS");
    static thread_local HashMap<String, sk_sp<SkTypeface>>* known;
    if (!known)
        known = new HashMap<String, sk_sp<SkTypeface>>;
    if (noMemory || known->size() > 2000)
        known->clear();
    auto typeface = known->ensure(makeString(familyName, '/', skFontStyle.weight(), '/', skFontStyle.width(), '/', static_cast<int>(skFontStyle.slant())), [&] {
        return fontManager().matchFamilyStyle(familyName.utf8().data(), skFontStyle);
    }).iterator->value;
"""))
# The scrolling thread and the thread that receives finger movements belong to the same group of urgent threads (see WebProcessMain).
patch("page/scrolling/ScrollingThread.cpp",
 ("#include <mutex>\n", "#include <mutex>\n#include <sys/resource.h>\n"),
 ("Thread::QOS::UserInteractive))\n{\n", "Thread::QOS::UserInteractive))\n{\n    m_runLoop->dispatch([] { setpriority(PRIO_PROCESS, 0, -10); });\n"))
patch("../WebKit/WebProcess/WebPage/EventDispatcher.cpp",
 ("#include <wtf/MainThread.h>\n", "#include <sys/resource.h>\n#include <wtf/MainThread.h>\n"),
 ("""CompletionHandler<void(bool)>&& completionHandler)
{
#if ENABLE(MOMENTUM_EVENT_DISPATCHER)
    if (m_momentum""", """CompletionHandler<void(bool)>&& completionHandler)
{
    static thread_local bool urgent;
    if (!urgent && !isMainRunLoop())
        urgent = !setpriority(PRIO_PROCESS, 0, -10);
#if ENABLE(MOMENTUM_EVENT_DISPATCHER)
    if (m_momentum"""))
