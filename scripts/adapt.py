"""Localize display boundaries while preserving model values and document identifiers."""
import re

def apply(output):
    helper = '''import Foundation

/// Resolve UI labels in the Chinese catalog; never use for identifiers or user content.
nonisolated func compositorZh(_ value: String) -> String {
    guard let path = Bundle.main.path(forResource: "zh-Hans", ofType: "lproj"),
          let bundle = Bundle(path: path) else { return value }
    let translated = bundle.localizedString(forKey: value, value: value, table: "Localizable")
    if translated != value { return translated }
    if value.hasSuffix("…") {
        let base = String(value.dropLast())
        return bundle.localizedString(forKey: base, value: base, table: "Localizable") + "…"
    }
    return value
}
'''
    (output / 'Compositor/UI/ChineseLocalization.swift').write_text(helper)
    changes = {}
    for path in (output / 'Compositor/UI').glob('*.swift'):
        if path.name == 'ChineseLocalization.swift': continue
        original = text = path.read_text()
        # Enum values are translated only at rendering; Picker tags remain their original types.
        text = re.sub(r'Text\(([^()\n]*\.rawValue)\)', r'Text(compositorZh(\1))', text)
        text = re.sub(r'Button\(([^()\n]*\.rawValue)\)', r'Button(compositorZh(\1))', text)
        # These exact helper arguments are fixed UI captions, not document / layer names.
        if not re.search(r'(?:let|var) title:\s*LocalizedStringKey', text):
            text = text.replace('Text(title)', 'Text(compositorZh(title))')
        if path.name in {'TransformInspector.swift', 'ColorPickerSheet.swift'}:
            text = text.replace('Text(label)', 'Text(compositorZh(label))')
        text = text.replace('Button(title, action:', 'Button(compositorZh(title), action:')
        text = text.replace('.help(help)', '.help(compositorZh(help))')
        if path.name == 'LassoControls.swift':
            text = text.replace('Text(session.tool == .marquee ? "Marquee" : session.tool == .wand ? "Magic" : "Lasso")', 'Text(compositorZh(session.tool == .marquee ? "Marquee" : session.tool == .wand ? "Magic" : "Lasso"))')
        # These are enum/preset captions, not arbitrary user-provided names.
        if path.name in {'LassoControls.swift', 'NewCanvasSheet.swift'}:
            text = text.replace('Text($0.title)', 'Text(compositorZh($0.title))')
        if text != original:
            path.write_text(text)
            changes[str(path.relative_to(output))] = sum(a != b for a, b in zip(original.splitlines(), text.splitlines()))
    path = output / 'Compositor/UI/BlendModePicker.swift'
    text = path.read_text()
    needle = 'for mode in group { button.addItem(withTitle: mode.rawValue) }'
    if text.count(needle) != 1: raise SystemExit('Blend mode menu changed; review required.')
    text = text.replace(needle, '''for mode in group {
                button.addItem(withTitle: compositorZh(mode.rawValue))
                button.lastItem?.representedObject = mode.rawValue
            }''')
    text = text.replace('LayerBlendMode(rawValue: $0.title)', '($0.representedObject as? String).flatMap { LayerBlendMode(rawValue: $0) }')
    text = text.replace('withTitle: (session.activeLayer?.blendMode ?? .normal).rawValue', 'withTitle: compositorZh((session.activeLayer?.blendMode ?? .normal).rawValue)')
    text = text.replace('withTitle: mode.rawValue', 'withTitle: compositorZh(mode.rawValue)')
    path.write_text(text)
    # Dynamic menu titles bypass SwiftUI's literal-key overload as well.
    path = output / 'Compositor/CompositorApp.swift'
    text = path.read_text()
    for expression in [
        'session.isMaskSelected ? "Invert Mask" : "Invert"',
        'kind.rawValue + (kind.isEditable ? "…" : "")',
        '"\\(kind.rawValue)…"',
    ]:
        text = text.replace('Button(' + expression + ')', 'Button(compositorZh(' + expression + '))')
    path.write_text(text)
    text = text.replace('session.lastFilter.map { "Last Filter: " + $0.rawValue } ?? "Last Filter"', 'session.lastFilter.map { compositorZh("Last Filter") + "：" + compositorZh($0.rawValue) } ?? compositorZh("Last Filter")')
    path.write_text(text)
    path = output / 'Compositor/ContentView.swift'
    text = path.read_text()
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if 'Text(session.tool == .marquee ?' in line:
            lines[index] = line.replace('Text(', 'Text(compositorZh(', 1) + ')'
    text = '\n'.join(lines) + '\n'
    text = text.replace('else if tool == .cloneStamp', 'else if tool == .type { Text("T").font(.system(size: 17, weight: .medium)) }\n                        else if tool == .cloneStamp')
    path.write_text(text)
    path = output / 'Compositor/UI/LayersPanel.swift'
    text = re.sub(r'Text\((session.document == nil \? "[^"\n]+" : "[^"\n]+")\)', r'Text(compositorZh(\1))', path.read_text())
    path.write_text(text)
    path = output / 'Compositor/UI/ProjectTabs.swift'
    text = path.read_text().replace('Text(tab.title)', 'Text(tab.session.projectURL == nil ? tab.title.replacingOccurrences(of: "Untitled", with: "未命名", options: .anchored) : tab.title)')
    path.write_text(text)
    # 1.5.5: new adjustment menus and channel-pack UI have dynamic labels.
    path = output / 'Compositor/CompositorApp.swift'
    text = path.read_text().replace('Button(kind.rawValue + "…")', 'Button(compositorZh(kind.rawValue + "…"))')
    path.write_text(text)
    path = output / 'Compositor/UI/ExportAsSheet.swift'
    text = path.read_text()
    text = text.replace('Picker(channel.rawValue,', 'Picker(compositorZh(channel.rawValue),')
    text = text.replace('Text(format == .psd ?', 'Text(compositorZh(format == .psd ?', 1)
    text = text.replace(': "sRGB")', ': "sRGB"))')
    text = text.replace('"CMYK – \\(profile?.name ?? "No profile")"', '"CMYK – \\(profile?.name ?? "无配置文件")"')
    text = text.replace('What fills the \\(channel.rawValue.lowercased()) channel: a layer or group read as grayscale, or solid black or white', '\\(compositorZh(channel.rawValue))通道的内容：按灰度读取的图层或组，或纯黑、纯白')
    text = text.replace('Other formats: TIFF and PDF\\(others.contains(.exr) ? ", EXR to keep light brighter than white" : ""), and Channel Pack for game textures', '其他格式：TIFF、PDF\\(others.contains(.exr) ? "、保留超白亮度的 EXR" : "")，以及用于游戏纹理的通道打包')
    path.write_text(text)
    path = output / 'Compositor/UI/FontListPanel.swift'
    if path.exists():
        text = path.read_text().replace('search.placeholderString = "Search Fonts"', 'search.placeholderString = compositorZh("Search Fonts")')
        text = text.replace('accessibilityDescription: "Clear search"', 'accessibilityDescription: compositorZh("Clear search")')
        path.write_text(text)
    # 1.5.7 moved the rail out of ContentView and introduced GIF/search UI.
    path = output / 'Compositor/UI/ToolRail.swift'
    if path.exists():
        text = path.read_text().replace('else if tool == .cloneStamp', 'else if tool == .type { Text("T").font(.system(size: 17, weight: .medium)) }\n                else if tool == .cloneStamp')
        text = text.replace('.help(tool.label)', '.help(compositorZh(tool.label))').replace('.accessibilityLabel(tool.label)', '.accessibilityLabel(compositorZh(tool.label))')
        path.write_text(text)
    path = output / 'Compositor/UI/LayerSearchControls.swift'
    if path.exists():
        text = path.read_text().replace('field.placeholderString = "Search Layers"', 'field.placeholderString = compositorZh("Search Layers")')
        text = text.replace('.help(searching ? "Close the search" : "Search layers by name")', '.help(compositorZh(searching ? "Close the search" : "Search layers by name"))')
        text = text.replace('.accessibilityLabel(searching ? "Close search" : "Search layers")', '.accessibilityLabel(compositorZh(searching ? "Close search" : "Search layers"))')
        path.write_text(text)
    path = output / 'Compositor/UI/GIFTimeline.swift'
    if path.exists():
        text = path.read_text().replace('.help(isPlaying ? "Pause" : "Play")', '.help(compositorZh(isPlaying ? "Pause" : "Play"))')
        text = text.replace('.accessibilityLabel(isPlaying ? "Pause" : "Play")', '.accessibilityLabel(compositorZh(isPlaying ? "Pause" : "Play"))')
        text = text.replace('Frame \\(frameNumber) of \\(frames.count)', '第 \\(frameNumber) 帧，共 \\(frames.count) 帧')
        text = text.replace(' · Original', ' · 原始时长').replace('Frame \\(number)', '第 \\(number) 帧')
        path.write_text(text)
    path = output / 'Compositor/UI/ExportAsSheet.swift'
    text = path.read_text()
    text = text.replace('Menu(chosen ? format.rawValue : "More")', 'Menu(compositorZh(chosen ? format.rawValue : "More"))')
    text = text.replace('.help(isGIFPreviewPlaying ? "Pause the animation preview." : "Play the animation preview.")', '.help(compositorZh(isGIFPreviewPlaying ? "Pause the animation preview." : "Play the animation preview."))')
    text = text.replace('.accessibilityLabel(isGIFPreviewPlaying ? "Pause animation preview" : "Play animation preview")', '.accessibilityLabel(compositorZh(isGIFPreviewPlaying ? "Pause animation preview" : "Play animation preview"))')
    text = text.replace('"Encoding frame \\(min($0.completed + 1, $0.total)) of \\($0.total)…"', '"正在编码第 \\(min($0.completed + 1, $0.total)) / \\($0.total) 帧…"')
    text = text.replace('?? "Updating…" : "Updating…"', '?? compositorZh("Updating…") : compositorZh("Updating…")')
    text = text.replace('1 frame · Still canvas', '1 帧 · 静态画布')
    text = text.replace('\\(schedule.frames.count) \\(schedule.frames.count == 1 ? "frame" : "frames")', '\\(schedule.frames.count) 帧')
    text = text.replace('Other formats: TIFF, PDF and GIF\\(others.contains(.exr) ? ", EXR to keep light brighter than white" : ""), and Channel Pack for game textures', '其他格式：TIFF、PDF、GIF\\(others.contains(.exr) ? "、保留超白亮度的 EXR" : "")，以及用于游戏纹理的通道打包')
    path.write_text(text)
    # 1.5.11: crop presets and align menu captions are dynamic String values.
    path = output / 'Compositor/UI/CropControls.swift'
    text = path.read_text().replace('Text($0)', 'Text(compositorZh($0))')
    path.write_text(text)
    path = output / 'Compositor/UI/TransformInspector.swift'
    text = path.read_text().replace('.help(title).accessibilityLabel(title)', '.help(compositorZh(title)).accessibilityLabel(compositorZh(title))')
    path.write_text(text)
    path = output / 'Compositor/CompositorApp.swift'
    text = path.read_text()
    for expression in ['alignment.rawValue', 'distribution.rawValue']:
        text = text.replace('Button(' + expression + ')', 'Button(compositorZh(' + expression + '))')
    path.write_text(text)
    # Rim Light numbers are display-only; preserve the model's light IDs and index.
    path = output / 'Compositor/UI/FilterSheet.swift'
    text = path.read_text().replace('Text("Light \\(index + 1)")', 'Text("光源 \\(index + 1)")')
    text = text.replace('Text(edit?.committing == true ? "Applying…" : "Working…")', 'Text(compositorZh(edit?.committing == true ? "Applying…" : "Working…"))')
    path.write_text(text)
    path = output / 'Compositor/UI/ColorPickerSheet.swift'
    text = path.read_text().replace('panel.show(title: state.target.title,', '''panel.show(title: {
                       if case .rimLight(let index) = state.target { return "颜色选择器（光源 \\(index + 1)）" }
                       return compositorZh(state.target.title)
                   }(),''')
    path.write_text(text)
    # 1.6: layer menu strings stay on the presentation side of model commands.
    path = output / 'Compositor/CompositorApp.swift'
    text = path.read_text()
    for expression in ['session.selectedClippingTitle', 'session.visibilityTitle', 'session.mergeTitle']:
        text = text.replace('Button(' + expression + ')', 'Button(compositorZh(' + expression + '))')
    path.write_text(text)
    path = output / 'Compositor/UI/NativeLayerList.swift'
    text = path.read_text()
    text = re.sub(r'NSMenuItem\(title: ([^,\n]+), action:', r'NSMenuItem(title: compositorZh(\1), action:', text)
    text = text.replace('NSMenu(title: "Add Mask")', 'NSMenu(title: compositorZh("Add Mask"))')
    text = text.replace('menuItem.title == "Add Mask"', 'menuItem.title == compositorZh("Add Mask")')
    path.write_text(text)
    path = output / 'Compositor/ContentView.swift'
    text = path.read_text().replace('Selection \\(size.width) × \\(size.height) px', '选区 \\(size.width) × \\(size.height) 像素')
    path.write_text(text)
    path = output / 'Compositor/IO/ProjectController.swift'
    text = path.read_text()
    for original, translated in [
        ('Export \\(layers.count) Layers as PNGs', '将 \\(layers.count) 个图层导出为 PNG'),
        ('“\\(existing[0].lastPathComponent)” already exists. Replace it?', '“\\(existing[0].lastPathComponent)”已存在。要替换吗？'),
        ('\\(existing.count) of these files already exist in “\\(url.lastPathComponent)”. Replace them?', '其中 \\(existing.count) 个文件已存在于“\\(url.lastPathComponent)”。要替换吗？'),
        ('“\\(empty[0])” has nothing to export', '“\\(empty[0])”没有可导出的内容'),
        ('\\(empty.count) layers have nothing to export', '\\(empty.count) 个图层没有可导出的内容'),
    ]:
        text = text.replace(original, translated)
    text = text.replace('panel.message = "Choose a folder for the layers’ PNGs."', 'panel.message = compositorZh("Choose a folder for the layers’ PNGs.")')
    text = text.replace('panel.prompt = "Export"', 'panel.prompt = compositorZh("Export")')
    text = text.replace('showError("Couldn’t export layers",', 'showError(compositorZh("Couldn’t export layers"),')
    path.write_text(text)
    # 1.6.3 footer menus moved to AppKit; translate labels at construction only.
    path = output / 'Compositor/UI/LayersPanel.swift'
    text = path.read_text()
    needle = 'super.init(title: title, action: #selector(choose), keyEquivalent: "")'
    if text.count(needle) != 1: raise SystemExit('Footer menu construction changed; review required.')
    text = text.replace(needle, 'super.init(title: compositorZh(title), action: #selector(choose), keyEquivalent: "")')
    for method in ['help', 'accessibilityLabel']:
        text = re.sub(r'\.' + method + r'\((session.selectedEffect[^\n]+)\)', '.' + method + r'(compositorZh(\1))', text)
    path.write_text(text)
    path = output / 'Compositor/UI/LevelsSheet.swift'
    text = re.sub(r'Text\((session.adjustmentOriginal[^\n]+)\)', r'Text(compositorZh(\1))', path.read_text())
    path.write_text(text)
    path = output / 'Compositor/ContentView.swift'
    text = path.read_text().replace('Text("\\(draft.kind == .line ? "Line" : "Shape") \\(size.text)")', 'Text("\\(draft.kind == .line ? "直线" : "形状") \\(size.text)")')
    path.write_text(text)
    # 1.6.4 appends a dynamic feather amount to selection dimensions.
    path = output / 'Compositor/ContentView.swift'
    text = path.read_text().replace(' · Feather \\($0) px', ' · 羽化 \\($0) 像素')
    path.write_text(text)
    path = output / 'Compositor/UI/LassoControls.swift'
    text = path.read_text().replace('.accessibilityLabel(operation.rawValue)', '.accessibilityLabel(compositorZh(operation.rawValue))')
    text = text.replace('.help("\\(operation.rawValue) the selection by this many pixels")', '.help("按此像素数\\(compositorZh(operation.rawValue))选区")')
    path.write_text(text)
    # Localize shape captions and the PSD export report without changing layer names.
    path = output / 'Compositor/UI/ShapeControls.swift'
    text = path.read_text().replace('Text(showsStroke ? "Fill" : "Color")', 'Text(compositorZh(showsStroke ? "Fill" : "Color"))')
    text = re.sub(r'\.help\(((?:editsLine|editsSelection|session\.displayedCornerRadius)[^)]*?)\)', r'.help(compositorZh(\1))', text)
    path.write_text(text)

    path = output / 'Compositor/IO/PSD/PSDWriter.swift'
    text = path.read_text()
    for message, translation in [
        ('Text drawn as pixels: ', '已栅格化文字：'),
        ('Effects drawn into the pixels: ', '已将效果合成到像素中：'),
        ('Adjustment layers left out: ', '已省略调整图层：'),
    ]:
        text = text.replace('"' + message, '"' + translation)
    text = text.replace(r' and \(matching.count - 3) more', r'，另有 \(matching.count - 3) 个')
    path.write_text(text)
    # The export test also checks the visible report text.
    path = output / 'CompositorTests/PSDExportTests.swift'
    path.write_text(path.read_text().replace('"Adjustment layers left out: “Levels”"', '"已省略调整图层：“Levels”"'))

    path = output / 'Compositor/UI/ExportAsSheet.swift'
    text = path.read_text().replace('Other formats: WebP for the web, TIFF, PDF and GIF', '其他格式：用于网页的 WebP、TIFF、PDF 和 GIF').replace('Other formats: TIFF, PDF and GIF', '其他格式：TIFF、PDF 和 GIF')
    text = text.replace(', EXR to keep light brighter than white', '、可保留超白亮度的 EXR')
    text = text.replace(', Channel Pack for game textures, and PSD to keep the layers for Photoshop', '、用于游戏纹理的通道打包，以及为 Photoshop 保留图层的 PSD')
    path.write_text(text)
    # Native dialog captions use String, not LocalizedStringKey.
    for path in (output / 'Compositor/IO').glob('*.swift'):
        if path.name == 'UpdateDriver.swift': continue  # Official updater is inactive.
        text = path.read_text()
        text = re.sub(r'(\.(?:title|messageText|informativeText) = )("[^"\\\n]*")(?=\s*$)', r'\1compositorZh(\2)', text, flags=re.MULTILINE)
        text = re.sub(r'(addButton\(withTitle: )("[^"\\\n]*")\)', r'\1compositorZh(\2))', text)
        path.write_text(text)
    # Upstream's menu tests assert English display text. Adapt only those assertions;
    # action selectors, enablement, model names and undo expectations remain original.
    path = output / 'CompositorTests/LayerTests.swift'
    text = path.read_text()
    text = re.sub(r'((?:subTitles|titles)\.contains\()"([^"\n]+)"\)', r'\1compositorZh("\2"))', text)
    text = re.sub(r'(\.title == )"([^"\n]+)"', r'\1compositorZh("\2")', text)
    text = text.replace('.title == session.mergeTitle', '.title == compositorZh(session.mergeTitle)')
    text = text.replace('let titles = menu.items.map(\\.title)', 'let titles = menu.items.map(\\.title)\n        #expect(compositorZh("Add Mask") == "添加蒙版")')
    path.write_text(text)
    # Movie timeline dynamic accessibility/help and inline failure display only.
    path = output / 'Compositor/UI/MovieFramePicker.swift'
    text = path.read_text()
    text = text.replace('observer == nil ? "Play" : "Pause"', 'compositorZh(observer == nil ? "Play" : "Pause")')
    text = text.replace('muted ? "Unmute movie" : "Mute movie"', 'compositorZh(muted ? "Unmute movie" : "Mute movie")')
    text = text.replace('Text(failure)', 'Text(compositorZh(failure))')
    path.write_text(text)
    path = output / 'Compositor/UI/CompositorSettingsView.swift'
    text = path.read_text()
    for value in ['tab.rawValue', '$0.rawValue', 'mcpDescription', 'note', 'problem', 'label', 'value']:
        text = text.replace('Text(' + value + ')', 'Text(compositorZh(' + value + '))')
    text = text.replace('.accessibilityLabel(tab.rawValue)', '.accessibilityLabel(compositorZh(tab.rawValue))')
    text = text.replace('.accessibilityHint(mcpDescription)', '.accessibilityHint(compositorZh(mcpDescription))')
    text = text.replace('Button(connect.claudeWaiting ? "Open Again" : "Connect")', 'Button(compositorZh(connect.claudeWaiting ? "Open Again" : "Connect"))')
    text = text.replace('Button(copied ? "Copied" : "Copy Setup")', 'Button(compositorZh(copied ? "Copied" : "Copy Setup"))')
    text = text.replace('updater.checkForUpdates()', 'openURL(URL(string: "https://github.com/skyyzc/Compositor-ZH/releases")!)')
    text = text.replace('.disabled(!canCheck)', '.disabled(false)')
    text = text.replace('updater.automaticallyChecksForUpdates = $0', 'updater.automaticallyChecksForUpdates = false')
    text = text.replace('.toggleStyle(.checkbox)', '.toggleStyle(.checkbox).disabled(true)')
    text = text.replace('https://github.com/robbietilton/Compositor/releases', 'https://github.com/skyyzc/Compositor-ZH/releases')
    path.write_text(text)
    path = output / 'Compositor/UI/PanelTitleBar.swift'
    path.write_text(path.read_text().replace('window.title = title', 'window.title = compositorZh(title)'))
    path = output / 'Compositor/IO/EditorAutomation.swift'
    text = path.read_text()
    text = re.sub(r'(alert\.(?:messageText|informativeText) = )("[^"\n]*")', r'\1compositorZh(\2)', text)
    text = re.sub(r'(addButton\(withTitle: )("[^"\n]*")', r'\1compositorZh(\2)', text)
    path.write_text(text)
    # Route the bundled MCP helper to this independent Chinese app.
    path = output / 'CompositorMCP/main.swift'
    path.write_text(path.read_text().replace('com.wonderassembly.compositor', 'local.compositor.zh'))
    path = output / 'Compositor/IO/MCPConnect.swift'
    text = path.read_text().replace('/Applications/Compositor.app', '/Applications/Compositor 中文.app').replace('com.wonderassembly.compositor', 'local.compositor.zh')
    path.write_text(text)
    path = output / 'Compositor/UI/ExportAsSheet.swift'
    text = path.read_text().replace('? "Lossless" :', '? compositorZh("Lossless") :')
    text = text.replace('? "At 100%, WebP is lossless: every pixel is kept, as in a PNG." :', '? compositorZh("At 100%, WebP is lossless: every pixel is kept, as in a PNG.") :')
    path.write_text(text)
    path = output / 'Compositor/UI/BrushControls.swift'
    path.write_text(path.read_text().replace('Label(kind.rawValue, systemImage:', 'Label(compositorZh(kind.rawValue), systemImage:'))
    path = output / 'Compositor/UI/KeyboardShortcuts.swift'
    text = path.read_text().replace('Text(definition.title)', 'Text(compositorZh(definition.title))').replace('Text(group)', 'Text(compositorZh(group))')
    text = text.replace('$0.title.localizedCaseInsensitiveContains(search)', '($0.title.localizedCaseInsensitiveContains(search) || compositorZh($0.title).localizedCaseInsensitiveContains(search))')
    path.write_text(text)
    path = output / 'Compositor/UI/CompositorSettingsView.swift'
    text = path.read_text().replace('Text(name)', 'Text(compositorZh(name))')
    text = text.replace('Text("Hidden filters are still available in Search Commands', 'Text("隐藏的滤镜仍可通过“搜索命令”使用')
    text = text.replace(r'Toggle("Show \(name) in menus",', r'Toggle("在菜单中显示\(compositorZh(name))",')
    path.write_text(text)
    path = output / 'Compositor/UI/CommandPalette.swift'
    text = path.read_text().replace('"Filter › \(kind.rawValue)…"', '"\(compositorZh("Filter")) › \(compositorZh(kind.rawValue))…"')
    text = text.replace('"Layer › New Adjustment Layer › \(kind.rawValue)…"', '"\(compositorZh("Layer")) › \(compositorZh("New Adjustment Layer")) › \(compositorZh(kind.rawValue))…"')
    path.write_text(text)
    path = output / 'CompositorTests/CommandPaletteTests.swift'
    text = path.read_text()
    start = text.index('func realMenuBarRunsItsCommands')
    head, tail = text[:start], text[start:]
    for english in ['Filter › Gaussian Blur…', 'View › Search Commands…', 'View › Zoom In', 'View › Pixel Grid (800% and above)', 'View', 'Pixel Grid (800% and above)']:
        parts = english.split(' › ')
        expression = ' + " › " + '.join('compositorZh("' + part + '")' for part in parts)
        tail = tail.replace('"' + english + '"', expression)
    tail = tail.replace('$0.title ==', 'compositorZh($0.title) ==')
    path.write_text(head + tail)
    path = output / 'CompositorTests/FilterMenuTests.swift'
    text = path.read_text()
    for english in ['Filter › Vignette…', 'Filter › Gaussian Blur…', 'Layer › New Adjustment Layer › Gaussian Blur…', 'Filter › Retro Print…']:
        expression = ' + " › " + '.join('compositorZh("' + part + '")' for part in english.split(' › '))
        text = text.replace('"' + english + '"', expression)
    text = text.replace('query: "gaussian blur"', 'query: compositorZh("Gaussian Blur")')
    text = text.replace('withTitle: "Filter"', 'withTitle: compositorZh("Filter")').replace('withTitle: "Retro Print…"', 'withTitle: compositorZh("Retro Print…")')
    path.write_text(text)
    path = output / 'Compositor/UI/CommandPalette.swift'
    text = path.read_text().replace('let title = titles.joined(separator: " › ")', 'let title = titles.map { compositorZh($0) }.joined(separator: " › ")')
    text = text.replace('!skipping.contains(item.title)', '!skipping.contains(item.title) && !skipping.map { compositorZh($0) }.contains(compositorZh(item.title))')
    path.write_text(text)
    # 2.2: movie quality needs its own captions: High/Low elsewhere mean range limits.
    path = output / 'Compositor/UI/ExportAsSheet.swift'
    text = path.read_text().replace(
        r'ForEach(MovieQuality.allCases, id: \.self) { Text(compositorZh($0.rawValue)).tag($0) }',
        r'ForEach(MovieQuality.allCases, id: \.self) { Text(compositorZh($0 == .high ? "High Quality" : $0 == .medium ? "Medium Quality" : "Low Quality")).tag($0) }')
    text = text.replace('Text("About " +', 'Text(compositorZh("About ") +')
    path.write_text(text)
    path = output / 'Compositor/IO/MovieExporter.swift'
    text = path.read_text().replace(
        'case .tooLarge: "MOV export supports up to 8,192 pixels per side. Export a smaller size."',
        'case .tooLarge: compositorZh("MOV export supports up to 8,192 pixels per side. Export a smaller size.")')
    text = text.replace(r'The movie for “\(name)” can’t be found. Right-click its timeline to relink it, then export again.',
                        r'找不到“\(name)”对应的视频。请右键单击其时间轴重新链接，然后再次导出。')
    path.write_text(text)
    path = output / 'Compositor/UI/CameraRawPresetMenu.swift'
    text = path.read_text().replace('Text(compositorZh(title))', 'Text(current == nil ? compositorZh("Presets") : title)')
    text = text.replace('.accessibilityValue(current?.name ?? "None")', '.accessibilityValue(current?.name ?? compositorZh("None"))')
    text = text.replace(r'Delete “\(name)”?', r'删除“\(name)”？').replace(r'Rename \(name)', r'重命名\(name)').replace(r'Delete \(name)', r'删除\(name)')
    path.write_text(text)
    path = output / 'Compositor/UI/CameraRawPresetMenu.swift'
    text = path.read_text().replace('failure = error.localizedDescription;', 'failure = presetFailure(error);')
    text += r'''
private func presetFailure(_ error: Error) -> String {
    guard let error = error as? CameraRawPresetError else { return error.localizedDescription }
    switch error {
    case .invalidName: return "预设名称须为 1 至 \(CameraRawPresetStore.nameLimit) 个字符。"
    case .nameTaken(let name): return "已存在名为“\(name)”的预设。"
    case .missing(let name): return "不存在名为“\(name)”的预设。"
    }
}
'''
    path.write_text(text)
    path = output / 'Compositor/UI/BrushControls.swift'
    path.write_text(path.read_text().replace('.help(brushHelp)', '.help(compositorZh(brushHelp))').replace('Label(compositorZh(kind.rawValue),', 'Label(kind == .light ? \"光影\" : compositorZh(kind.rawValue),'))
    path = output / 'Compositor/UI/CompositorSettingsView.swift'
    text = path.read_text().replace('Text(directImageSaveDescription)', 'Text(compositorZh(directImageSaveDescription))').replace('.accessibilityHint(directImageSaveDescription)', '.accessibilityHint(compositorZh(directImageSaveDescription))')
    path.write_text(text)
    return changes
