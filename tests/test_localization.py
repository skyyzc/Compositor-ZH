import pathlib, subprocess, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]

class LocalizationRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run(['python3', str(ROOT / 'scripts/prepare.py')], check=True)

    def read(self, path):
        return (ROOT / 'build-source/Compositor' / path).read_text()

    def test_movie_export_display_preserves_quality_and_layer_names(self):
        sheet = self.read('UI/ExportAsSheet.swift')
        self.assertIn('Text(compositorZh($0 == .high ? "High Quality"', sheet)
        self.assertIn('Text(compositorZh("About ") +', sheet)
        self.assertIn('"Low Quality")).tag($0)', sheet)
        movie = self.read('IO/MovieExporter.swift')
        self.assertIn('case high = "High", medium = "Medium", low = "Low"', movie)
        self.assertIn('case .tooLarge: compositorZh("MOV export supports', movie)
        self.assertIn(r'找不到“\(name)”对应的视频。', movie)
        self.assertIn('case .missing(let name):', movie)

    def test_screenshot_captions_use_translator(self):
        canvas = self.read('UI/NewCanvasSheet.swift')
        self.assertIn('Text(compositorZh(title))', canvas)  # dimension and CyclePill
        lasso = self.read('UI/LassoControls.swift')
        self.assertIn('Text(compositorZh($0.rawValue))', lasso)
        self.assertIn('options: LassoKind.marqueeChoices', lasso)
        self.assertIn('session.marqueeKind = kind', lasso)
        self.assertIn('.accessibilityLabel(compositorZh(operation.rawValue))', lasso)
        self.assertIn('session.modifySelection(operation, by: session.selectionModifyAmount)', lasso)
        self.assertIn('按此像素数', lasso)
        self.assertIn('Text(compositorZh(session.tool == .marquee', lasso)

    def test_blend_mode_uses_stable_identity(self):
        blend = self.read('UI/BlendModePicker.swift')
        self.assertIn('button.lastItem?.representedObject = mode.rawValue', blend)
        self.assertNotIn('LayerBlendMode(rawValue: $0.title)', blend)
        self.assertIn('withTitle: compositorZh(mode.rawValue)', blend)

    def test_filter_and_status_feedback(self):
        app = self.read('CompositorApp.swift')
        self.assertIn('compositorZh("Last Filter")', app)
        self.assertIn('Button(compositorZh("\\(kind.rawValue)…"))', app)
        self.assertIn('Text(compositorZh(session.tool == .marquee', self.read('ContentView.swift'))
        self.assertIn('Text(compositorZh(session.document == nil', self.read('UI/LayersPanel.swift'))
        self.assertIn('tab.session.projectURL == nil ?', self.read('UI/ProjectTabs.swift'))
        terms = dict(line.split('\t') for line in (ROOT / 'translations/zh-Hans.tsv').read_text().splitlines() if line.strip())
        for key in ['Progressive Blur', 'Bloom / Glow', 'Scanlines', 'Tonal Contrast', 'Camera Raw Filter']:
            self.assertIn(key, terms)

    def test_new_release_display_boundaries(self):
        export = self.read('UI/ExportAsSheet.swift')
        self.assertIn('Picker(compositorZh(channel.rawValue),', export)
        self.assertIn('Text(layer.name).tag(ChannelPack.Source.layer(layer.id))', export)
        self.assertIn('Text(compositorZh(format == .psd ?', export)
        self.assertIn('compositorZh("Search Fonts")', self.read('UI/FontListPanel.swift'))
        self.assertIn('Button(compositorZh(kind.rawValue + "…"))', self.read('CompositorApp.swift'))
        project = (ROOT / 'build-source/Compositor.xcodeproj/project.pbxproj').read_text()
        self.assertIn('PRODUCT_MODULE_NAME = Compositor;', project)
        self.assertIn('PRODUCT_BUNDLE_IDENTIFIER = com.wonderassembly.compositor.tests;', project)
        self.assertEqual(project.count('PRODUCT_NAME = "Compositor 中文";'), 2)

    def test_gif_lens_and_moved_rail(self):
        self.assertIn('tool == .type { Text("T")', self.read('UI/ToolRail.swift'))
        self.assertIn('compositorZh("Search Layers")', self.read('UI/LayerSearchControls.swift'))
        self.assertIn(' · 原始时长', self.read('UI/GIFTimeline.swift'))
        self.assertIn('1 帧 · 静态画布', self.read('UI/ExportAsSheet.swift'))
        self.assertIn('Text(layer.name).tag(ChannelPack.Source.layer(layer.id))', self.read('UI/ExportAsSheet.swift'))
        self.assertIn('Text(compositorZh($0.rawValue)).tag($0)', self.read('UI/FilterSheet.swift'))

    def test_native_localized_keys_remain_native(self):
        panel = self.read('UI/LayersPanel.swift')
        self.assertIn('let title: LocalizedStringKey', panel)
        self.assertIn('Text(title).font(.callout.weight(.medium))', panel)
        self.assertNotIn('Text(compositorZh(title))', panel)

    def test_project_compatibility_loader_unchanged(self):
        original = ROOT / 'upstream/Compositor/IO/ProjectStore.swift'
        generated = ROOT / 'build-source/Compositor/IO/ProjectStore.swift'
        self.assertEqual(original.read_bytes(), generated.read_bytes())
        terms = dict(line.split('\t') for line in (ROOT / 'translations/zh-Hans.tsv').read_text().splitlines() if line.strip())
        for key in ['Direction', 'One Way', 'Both Ways', "Soften the copies, more the farther they're pushed"]:
            self.assertIn(key, terms)

    def test_reordered_filter_menu_keeps_translated_labels(self):
        app = self.read('CompositorApp.swift')
        helper = app.split('private func filterMenuItem', 1)[1].split('var body:', 1)[0]
        self.assertIn('Button(compositorZh("\\(kind.rawValue)…"))', helper)
        terms = dict(line.split('\t') for line in (ROOT / 'translations/zh-Hans.tsv').read_text().splitlines() if line.strip())
        for key in ['Vignette', 'Lens Effects', 'Tonal Contrast']:
            self.assertIn(key, terms)

    def test_crop_and_alignment_display_boundaries(self):
        crop = self.read('UI/CropControls.swift')
        self.assertIn('Text(compositorZh($0))', crop)
        self.assertIn('Text(session.cropRatioChoice).tag(session.cropRatioChoice)', crop)
        self.assertIn('if choice == "Custom"', crop)
        app = self.read('CompositorApp.swift')
        for expression in ['alignment.rawValue', 'distribution.rawValue']:
            self.assertIn('Button(compositorZh(' + expression + '))', app)
        inspector = self.read('UI/TransformInspector.swift')
        self.assertIn('.help(compositorZh(title)).accessibilityLabel(compositorZh(title))', inspector)
        terms = dict(line.split('\t') for line in (ROOT / 'translations/zh-Hans.tsv').read_text().splitlines() if line.strip())
        for key in ['Align Left Edges', 'Distribute Horizontal Spacing (three or more layers)', 'Fringe', 'Sharpen', 'Custom ratio']:
            self.assertIn(key, terms)

    def test_rim_light_display_boundaries(self):
        sheet = self.read('UI/FilterSheet.swift')
        self.assertIn('Text("光源 \\(index + 1)")', sheet)
        self.assertIn('Text(compositorZh(edit?.committing', sheet)
        picker = self.read('UI/ColorPickerSheet.swift')
        self.assertIn('if case .rimLight(let index) = state.target', picker)
        self.assertIn('颜色选择器（光源 \\(index + 1)）', picker)
        terms = dict(line.split('\t') for line in (ROOT / 'translations/zh-Hans.tsv').read_text().splitlines() if line.strip())
        for key in ['Rim Light', 'Finding the subject…', 'Add Light', 'Remove this light']:
            self.assertIn(key, terms)

    def test_volumetric_and_native_layer_menu_boundaries(self):
        menu = self.read('UI/NativeLayerList.swift')
        self.assertIn('NSMenuItem(title: compositorZh(exportTitle)', menu)
        self.assertIn('NSMenuItem(title: compositorZh(session.selectedClippingTitle)', menu)
        self.assertIn('menuItem.title == compositorZh("Add Mask")', menu)
        self.assertIn('#selector(exportLayersAction)', menu)
        self.assertIn('Button(compositorZh(session.visibilityTitle))', self.read('CompositorApp.swift'))
        controller = self.read('IO/ProjectController.swift')
        self.assertIn('panel.nameFieldStringValue = names[0]', controller)
        self.assertIn('Self.fileName(layer.name)', controller)
        self.assertIn(r'“\(existing[0].lastPathComponent)”已存在', controller)
        original = (ROOT / 'upstream/Compositor/IO/ProjectController.swift').read_text()
        self.assertEqual(original.split('static func fileName', 1)[1].split('private func run', 1)[0], controller.split('static func fileName', 1)[1].split('private func run', 1)[0])
        self.assertEqual((ROOT / 'upstream/Compositor/IO/DepthModel.swift').read_bytes(), (ROOT / 'build-source/Compositor/IO/DepthModel.swift').read_bytes())
        terms = dict(line.split('\t') for line in (ROOT / 'translations/zh-Hans.tsv').read_text().splitlines() if line.strip())
        for key in ['Volumetric Light', 'Extract Depth', 'Getting depth…', 'Depth Contrast', 'Keep Subject Clear', 'Export Layers as PNGs…']:
            self.assertIn(key, terms)

    def test_upstream_menu_assertions_follow_display_language(self):
        text = (ROOT / 'build-source/CompositorTests/LayerTests.swift').read_text()
        self.assertIn('#expect(compositorZh("Add Mask") == "添加蒙版")', text)
        self.assertIn('titles.contains(compositorZh("Duplicate Layer"))', text)
        self.assertIn('session.history.undoName == "Duplicate Layer"', text)
        self.assertIn('coordinator.toggleMaskAction(nil)', text)
        self.assertIn('mergeItem.isEnabled == session.canMergeLayers', text)

    def test_noise_and_appkit_footer_display(self):
        footer = self.read('UI/LayersPanel.swift')
        self.assertIn('super.init(title: compositorZh(title), action: #selector(choose)', footer)
        self.assertIn('run = action', footer)
        self.assertIn('Text(compositorZh(session.adjustmentOriginal', self.read('UI/LevelsSheet.swift'))
        self.assertIn('draft.kind == .line ? "直线" : "形状"', self.read('ContentView.swift'))
        terms = dict(line.split('\t') for line in (ROOT / 'translations/zh-Hans.tsv').read_text().splitlines() if line.strip())
        for key in ['Reduce Noise', 'Preserve Details', 'Color Noise', 'Distances', 'New filter layer']:
            self.assertIn(key, terms)

    def test_document_models_unchanged(self):
        for original in (ROOT / 'upstream/Compositor/Document').rglob('*'):
            if original.is_file():
                generated = ROOT / 'build-source/Compositor/Document' / original.relative_to(ROOT / 'upstream/Compositor/Document')
                self.assertEqual(original.read_bytes(), generated.read_bytes(), str(original))

if __name__ == '__main__': unittest.main()
