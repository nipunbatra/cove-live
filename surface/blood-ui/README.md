# Cove UI 0.17

A Blood component library for native Cove apps. [Source](lib.blood) · [Component tests](components_tests.blood) · [Interactive gallery](../gallery/main.blood) · [Workspace](../workspace.blood)

![Cove UI in the running Linux guest](../../docs/images/gallery.png)

## Try the gallery

In Cove Live, press F9, enter `app:gallery` and press Return. Or run `cove-gallery` in Terminal. Pick an accent, toggle contrast and type a sample document name. Return changes the selection label. Reset sample restores the starting values. The example runs in its own Blood executable and keeps everything in memory.

## Use the package

`coveui` is a local package in the [surface workspace](../README.md). It depends on upstream [Blood UI](https://github.com/anomalyco/blood/tree/v0.0.27/pkg/ui) for layout, events, text, accessibility metadata and native rendering. It has no dependency on the Cove shell, Python services or the desktop's message type. The desktop and gallery use different state and message types.

To add a consumer, register its folder in [workspace.blood](../workspace.blood) and use the dependencies in [gallery/package.blood](../gallery/package.blood). A minimal example for the gallery's `Sample` and `Action` types follows.

```blood
fn appearance_controls(s:Sample,mut v:ui.View<Action>) {
    let p=coveui.palette(s.theme)
    coveui.label(mut v,"heading","Appearance",p.ink,14.0,true)
    coveui.chip(mut v,p,"dark","Dark",s.theme.dark,.Mode(true))
    coveui.chip(mut v,p,"strong","Increase contrast",s.theme.strong,.Contrast)
}
```

The view sends typed actions. The app updates its state and redraws. Use stable keys for each control so that focus survives updates. Keep persistence, keyboard commands and platform operations in the app.

| API | Purpose |
| --- | --- |
| `Appearance`, `palette`, `accent` | Light and dark surfaces, seven accents, border and text contrast |
| `button`, `field`, `selection` | Styles for idle, hovered, pressed and selected controls |
| `chip`, `label` | Typed actions and typography |
| [`lights`, `traffic_name`](chrome.blood) | Labeled window buttons with typed callbacks for close, minimize and maximize |
| `elevated`, `segment` | Bordered surfaces and selected toolbar controls in both themes |
| `drop_target` | Hit testing for four workspace destinations, excluding the gaps |
| `command`, `tool` | Render labeled actions with consistent padding, pointer feedback and selected styles |
| `action_name` | Expand compact glyphs into accessible action names |
| `caption`, `hairline` | Fit a window title while keeping its full accessible label and separate action groups |
| `clipped` | Fit text to a measured width without slicing through a UTF-8 code point |
| `scale`, `next` | Clamp the interface scale and wrap keyboard selection in either direction |

## Build and test independently

Use the [pinned ARM64 Debian toolchain](../README.md#change-and-test). Run from the repository root. The fetch step requires network access on an empty package cache.

```sh
cd surface
export PATH=/opt/blood:$PATH BLOOD_CC=clang-19 BLOOD_CPU=generic BLOOD_CALLS=off
blood pkg fetch --frozen
blood check --offline
blood test --engine native --offline -k coveui. -k gallery.
blood build gallery.main --offline -o /tmp/cove-gallery
LD_LIBRARY_PATH=../guest/native /tmp/cove-gallery
```

The final command needs a display. The 37 focused tests run without launching a desktop. Run `blood test --engine native --offline` and `blood lint` from the same directory before changing the shared API. Check both consumers at compact and regular widths. Contrast and scaling are visual aids. [Toolbar tests](toolbar_tests.blood) cover the names of compact actions. [Chrome tests](chrome_tests.blood) cover control labels, styles and hit testing. Cove adds a spoken summary shortcut, but full Linux screen-reader traversal is still missing.
