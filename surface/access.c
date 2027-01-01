// Linux transport for the semantic snapshots from Blood. No drawing or input injection.
#include <atk/atk.h>
#include <atk-bridge.h>
#include <glib-unix.h>
#include <sys/socket.h>
#include <unistd.h>
#include <string.h>

typedef struct { AtkObject base; GPtrArray *items; AtkStateSet *state; } CoveNode;
typedef AtkObjectClass CoveNodeClass;
G_DEFINE_TYPE(CoveNode, cove_node, ATK_TYPE_OBJECT)
typedef CoveNode CoveFrame;
typedef CoveNodeClass CoveFrameClass;
G_DEFINE_TYPE_WITH_CODE(CoveFrame, cove_frame, cove_node_get_type(),
                        G_IMPLEMENT_INTERFACE(ATK_TYPE_WINDOW, NULL))
static void cove_frame_init(CoveFrame *self) {}
static void cove_frame_class_init(CoveFrameClass *klass) {}

static AtkObject *app, *frame;
static GMainLoop *loop;
static gint count(AtkObject *obj) { return ((CoveNode *)obj)->items->len; }
static AtkObject *child(AtkObject *obj, gint n) {
    if (n < 0 || n >= count(obj)) return NULL;
    return g_object_ref(g_ptr_array_index(((CoveNode *)obj)->items, n));
}
static gint position(AtkObject *obj) {
    CoveNode *parent = (CoveNode *)atk_object_get_parent(obj);
    guint i;
    return parent && g_ptr_array_find(parent->items, obj, &i) ? (gint)i : -1;
}
static AtkStateSet *states(AtkObject *obj) { return g_object_ref(((CoveNode *)obj)->state); }
static void finalize(GObject *obj) {
    CoveNode *n = (CoveNode *)obj;
    g_ptr_array_unref(n->items);
    g_object_unref(n->state);
    G_OBJECT_CLASS(cove_node_parent_class)->finalize(obj);
}
static void cove_node_class_init(CoveNodeClass *k) {
    k->get_n_children = count;
    k->ref_child = child;
    k->get_index_in_parent = position;
    k->ref_state_set = states;
    G_OBJECT_CLASS(k)->finalize = finalize;
}
static void cove_node_init(CoveNode *n) {
    n->items = g_ptr_array_new_with_free_func(g_object_unref);
    n->state = atk_state_set_new();
    atk_state_set_add_state(n->state, ATK_STATE_ENABLED);
    atk_state_set_add_state(n->state, ATK_STATE_SENSITIVE);
    atk_state_set_add_state(n->state, ATK_STATE_SHOWING);
    atk_state_set_add_state(n->state, ATK_STATE_VISIBLE);
}
static void flag(AtkObject *obj, AtkStateType state, gboolean yes) {
    AtkStateSet *set = ((CoveNode *)obj)->state;
    if (yes ? atk_state_set_add_state(set,state) : atk_state_set_remove_state(set,state))
        atk_object_notify_state_change(obj, state, yes);
}
static AtkObject *append(AtkObject *parent, AtkRole role, const gchar *name) {
    AtkObject *node = g_object_new(role==ATK_ROLE_FRAME ? cove_frame_get_type() : cove_node_get_type(), NULL);
    atk_object_initialize(node,NULL);
    atk_object_set_role(node,role);
    atk_object_set_name(node,name);
    if (parent) {
        atk_object_set_parent(node,parent);
        g_ptr_array_add(((CoveNode *)parent)->items,node);
        g_signal_emit_by_name(parent,"children-changed::add",count(parent)-1,node,NULL);
    }
    return node;
}
static AtkRole role_of(char c) {
    switch(c) {
        case 'f': return ATK_ROLE_LIST_ITEM;
        case 'b': return ATK_ROLE_PUSH_BUTTON;
        case 'd': return ATK_ROLE_DIALOG;
        case 's': return ATK_ROLE_ENTRY;
        case 't': return ATK_ROLE_PAGE_TAB;
        case 'h': return ATK_ROLE_HEADING;
        default: return ATK_ROLE_LABEL;
    }
}
// Keep object identity for unchanged slots. Remove stale rows before focus events.
static void snapshot(char *message) {
    char **rows = g_strsplit(message,"\n",128);
    gboolean active = rows[0] && rows[0][0]=='1';
    int n = 0;
    if (rows[0]) while (rows[n+1] && strlen(rows[n+1])>=4) n++;
    GPtrArray *items = ((CoveNode *)frame)->items;
    for (int i=count(frame)-1;i>=n;--i) {
        AtkObject *old=g_ptr_array_index(items,i);
        flag(old,ATK_STATE_FOCUSED,FALSE);
        g_signal_emit_by_name(frame,"children-changed::remove",i,old,NULL);
        atk_object_set_parent(old,NULL);
        flag(old,ATK_STATE_DEFUNCT,TRUE);
        g_ptr_array_remove_index(items,i);
    }
    gboolean changed = atk_state_set_contains_state(((CoveNode *)frame)->state,ATK_STATE_ACTIVE)!=active;
    AtkObject *focus = NULL;
    for (int i=0;i<n;i++) {
        char *s=rows[i+1];
        AtkRole role=role_of(s[0]);
        AtkObject *obj=i<count(frame) ? g_ptr_array_index(items,i) : append(frame,role,s+3);
        if (atk_object_get_role(obj)!=role) atk_object_set_role(obj,role);
        if (g_strcmp0(atk_object_get_name(obj),s+3)) atk_object_set_name(obj,s+3);
        flag(obj,ATK_STATE_FOCUSABLE,role!=ATK_ROLE_HEADING);
        flag(obj,ATK_STATE_SELECTABLE,s[0]=='f'||s[0]=='t');
        flag(obj,ATK_STATE_SELECTED,s[2]=='1');
        if (active && s[1]=='1') focus=obj;
        else flag(obj,ATK_STATE_FOCUSED,FALSE);
    }
    if (changed) {
        flag(frame,ATK_STATE_ACTIVE,active);
        g_signal_emit_by_name(frame,active ? "activate" : "deactivate");
    }
    if (focus) flag(focus,ATK_STATE_FOCUSED,TRUE);
    g_strfreev(rows);
}
static gboolean receive(gint fd,GIOCondition state,gpointer data) {
    char buf[65537];
    ssize_t n=recv(fd,buf,sizeof(buf)-1,0);
    if (n<=0) {g_main_loop_quit(loop);return G_SOURCE_REMOVE;}
    buf[n]=0;
    if (g_utf8_validate(buf,n,NULL)) snapshot(buf);
    return G_SOURCE_CONTINUE;
}
static AtkObject *root(void) { return app; }
static const char *toolkit(void) { return "Blood"; }
static const char *version(void) { return "0.17"; }

// ATK calls the host toolkit to subscribe to state, child and window signals.
typedef struct { guint signal; gulong hook; } Subscription;
static Subscription listeners[128];
static guint listen_signal(GSignalEmissionHook callback, const gchar *type) {
    gchar **parts=g_strsplit(type,":",3);
    guint id=0;
    if (g_strv_length(parts)==3) {
        GType target=g_type_from_name(parts[1]);
        guint signal=target ? g_signal_lookup(parts[2],target) : 0;
        if (signal) for (guint i=1;i<G_N_ELEMENTS(listeners);i++) {
            if (listeners[i].hook) continue;
            gulong hook=g_signal_add_emission_hook(signal,0,callback,g_strdup(type),g_free);
            if (hook) { listeners[i]=(Subscription){signal,hook}; id=i; }
            break;
        }
    }
    g_strfreev(parts);
    return id;
}
static void unlisten(guint id) {
    if (id<G_N_ELEMENTS(listeners) && listeners[id].hook) {
        g_signal_remove_emission_hook(listeners[id].signal,listeners[id].hook);
        listeners[id].hook=0;
    }
}

int main(void) {
    g_set_prgname("cove-files");
    g_set_application_name("Cove Files");
    AtkUtilClass *util=g_type_class_ref(ATK_TYPE_UTIL);
    util->get_root=root;
    util->add_global_event_listener=listen_signal;
    util->remove_global_event_listener=unlisten;
    util->get_toolkit_name=toolkit;
    util->get_toolkit_version=version;
    app=append(NULL,ATK_ROLE_APPLICATION,"Cove Files");
    frame=append(app,ATK_ROLE_FRAME,"Cove Files");
    if (atk_bridge_adaptor_init(NULL,NULL)!=0) return 1;
    loop=g_main_loop_new(NULL,FALSE);
    g_unix_fd_add(STDIN_FILENO,G_IO_IN|G_IO_HUP|G_IO_ERR,receive,NULL);
    g_main_loop_run(loop);
    g_main_loop_unref(loop);
    // The bridge owns weak registrations until process exit.
    // Exit tears down the AT-SPI connection and its signal handlers.
    g_type_class_unref(util);
    return 0;
}
