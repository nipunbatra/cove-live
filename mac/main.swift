import AppKit
import Virtualization

let files = FileManager.default
func error(_ message: String) -> NSError {
    NSError(domain: "CoveVM", code: 1, userInfo: [NSLocalizedDescriptionKey: message])
}
func log(_ text: String) { FileHandle.standardError.write(Data((text + "\n").utf8)) }

@MainActor
final class Launcher: NSObject, NSApplicationDelegate, @preconcurrency VZVirtualMachineDelegate, NSWindowDelegate {
    var vm: VZVirtualMachine!
    var window: NSWindow!
    let testMode = CommandLine.arguments.count == 3 && CommandLine.arguments[1] == "--test-vm"
    var stopping = false
    var done = false
    var shareLabel: NSMenuItem!
    var stopSharing: NSMenuItem!
    private let title = "Cove Live 0.14  ·  Linux workspace"
    var storage: URL {
        if testMode { return URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true) }
        return files.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("Cove Live 0.14", isDirectory: true)
    }
    func applicationDidFinishLaunching(_ notification: Notification) {
        do {
            guard VZVirtualMachine.isSupported else { throw error("This Mac cannot start the Apple virtualization service.") }
            let iso = Bundle.main.bundleURL.deletingLastPathComponent().appendingPathComponent("Cove-Live-arm64.iso")
            guard files.fileExists(atPath: iso.path) else { throw error("Keep Cove VM.app beside Cove-Live-arm64.iso, then reopen the app.") }
            try files.createDirectory(at: storage, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
            let data = storage.appendingPathComponent("CoveData.raw")
            if !files.fileExists(atPath: data.path) {
                let staging = storage.appendingPathComponent(UUID().uuidString)
                try files.createDirectory(at: staging, withIntermediateDirectories: false)
                defer { try? files.removeItem(at: staging) }
                guard let archive = Bundle.main.url(forResource: "CoveData", withExtension: "tar.gz") else { throw error("The blank disk template is missing.") }
                let unpack = Process()
                unpack.executableURL = URL(fileURLWithPath: "/usr/bin/tar")
                unpack.arguments = ["-xSf",archive.path,"-C",staging.path,"CoveData.raw"]
                try unpack.run()
                unpack.waitUntilExit()
                guard unpack.terminationStatus == 0 else { throw error("Could not create a new virtual disk.") }
                try files.moveItem(at: staging.appendingPathComponent("CoveData.raw"), to: data)
            }
            let config = VZVirtualMachineConfiguration()
            config.cpuCount = min(4, VZVirtualMachineConfiguration.maximumAllowedCPUCount)
            config.memorySize = 4 * 1024 * 1024 * 1024
            let firmware = VZEFIBootLoader()
            let vars = storage.appendingPathComponent("EFI.vars")
            firmware.variableStore = files.fileExists(atPath: vars.path)
                ? VZEFIVariableStore(url:vars) : try VZEFIVariableStore(creatingVariableStoreAt:vars)
            config.bootLoader = firmware
            config.storageDevices = try [(iso,true),(data,false)].map { url, readOnly in
                VZVirtioBlockDeviceConfiguration(attachment: try VZDiskImageStorageDeviceAttachment(url:url,readOnly:readOnly))
            }
            let network = VZVirtioNetworkDeviceConfiguration()
            network.attachment = VZNATNetworkDeviceAttachment()
            config.networkDevices = [network]
            let incoming = VZVirtioFileSystemDeviceConfiguration(tag:"CoveMac")
            incoming.share = VZMultipleDirectoryShare(directories:[:])
            config.directorySharingDevices = [incoming]
            config.entropyDevices = [VZVirtioEntropyDeviceConfiguration()]
            let gpu = VZVirtioGraphicsDeviceConfiguration()
            gpu.scanouts = [VZVirtioGraphicsScanoutConfiguration(widthInPixels:1440,heightInPixels:900)]
            config.graphicsDevices = [gpu]
            config.keyboards = [VZUSBKeyboardConfiguration()]
            config.pointingDevices = [VZUSBScreenCoordinatePointingDeviceConfiguration()]
            let audio = VZVirtioSoundDeviceConfiguration()
            let output = VZVirtioSoundDeviceOutputStreamConfiguration()
            output.sink = VZHostAudioOutputStreamSink()
            audio.streams = [output]
            config.audioDevices = [audio]
            if testMode {
                let console = VZVirtioConsoleDeviceSerialPortConfiguration()
                console.attachment = VZFileHandleSerialPortAttachment(fileHandleForReading: .standardInput, fileHandleForWriting: .standardOutput)
                config.serialPorts = [console]
            }
            try config.validate()
            vm = VZVirtualMachine(configuration: config)
            vm.delegate = self
            setupWindow()
            vm.start { [weak self] result in
                switch result {
                case .failure(let e): self?.fail(e)
                case .success:
                    log("Cove VM started")
                    if self?.testMode == true, let path = ProcessInfo.processInfo.environment["COVE_VM_TEST_SHARE"] {
                        self?.share(URL(fileURLWithPath:path, isDirectory:true))
                    }
                }
            }
        } catch { fail(error) }
    }
    func setupWindow() {
        let menu = NSMenu()
        let item = NSMenuItem()
        menu.addItem(item)
        let app = NSMenu()
        item.submenu = app
        app.autoenablesItems = false
        shareLabel = app.addItem(withTitle:"Share Mac Folder Read-Only…",action:#selector(pickFolder),keyEquivalent:"")
        stopSharing = app.addItem(withTitle:"Stop Sharing",action:#selector(unshare),keyEquivalent:"")
        stopSharing.isEnabled = false
        app.addItem(.separator())
        app.addItem(withTitle:"Show Virtual Disk",action:#selector(showDisk),keyEquivalent:"")
        app.addItem(withTitle:"Shut Down Cove",action:#selector(shutdown),keyEquivalent:"")
        app.addItem(.separator())
        app.addItem(withTitle:"Quit Cove VM",action:#selector(NSApplication.terminate(_:)),keyEquivalent:"q")
        for entry in app.items where entry.action != #selector(NSApplication.terminate(_:)) { entry.target = self }
        NSApp.mainMenu = menu
        let view = VZVirtualMachineView()
        view.virtualMachine = vm
        view.capturesSystemKeys = false
        window = NSWindow(contentRect:NSRect(x:0,y:0,width:1152,height:720),styleMask:[.titled,.closable,.miniaturizable,.resizable],backing:.buffered,defer:false)
        window.title = title
        window.contentView = view
        window.isReleasedWhenClosed = false
        window.delegate = self
        window.center()
        window.makeKeyAndOrderFront(nil)
        window.makeFirstResponder(view)
        NSApp.activate(ignoringOtherApps:true)
    }
    @objc func pickFolder() {
        guard vm.state == .running, !stopping else { NSSound.beep(); return }
        let panel = NSOpenPanel()
        panel.title = "Share one Mac folder with Cove"
        panel.message = "Linux programs can read every file in this folder, including hidden files. Choose only a folder you trust the guest to read. Open Linux → Mac Folder in Cove to view it. Sharing ends when the VM shuts down."
        panel.prompt = "Share Read-Only"
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.allowsMultipleSelection = false
        panel.beginSheetModal(for:window) { [weak self] result in
            if result == .OK, let folder = panel.url { self?.share(folder) }
        }
    }
    @objc func unshare() { share(nil) }
    private func share(_ directory: URL?) {
        guard vm.state == .running, !stopping,
              let device = vm.directorySharingDevices.first as? VZVirtioFileSystemDevice else { return }
        var shares = [String:VZSharedDirectory]()
        if let directory {
            shares["Shared"] = VZSharedDirectory(url:directory, readOnly:true)
        }
        device.share = VZMultipleDirectoryShare(directories:shares)
        window.title = directory.map { title + "  ·  Reading " + $0.lastPathComponent } ?? title
        stopSharing.isEnabled = directory != nil
        shareLabel.title = directory == nil ? "Share Mac Folder Read-Only…" : "Change Shared Folder…"
    }
    @objc func showDisk() { NSWorkspace.shared.open(storage) }
    @objc func shutdown() {
        if stopping || done { return }
        do {
            try vm.requestStop()
            stopping = true
            window.title = "Cove Live  ·  Shutting down…"
        } catch { NSApp.presentError(error) }
    }
    func windowShouldClose(_ sender:NSWindow) -> Bool { shutdown(); return done }
    func applicationShouldTerminate(_ sender:NSApplication) -> NSApplication.TerminateReply {
        if done || vm == nil || vm.state == .stopped { return .terminateNow }
        shutdown()
        return .terminateCancel
    }
    func guestDidStop(_ virtualMachine:VZVirtualMachine) {
        log("Guest powered off")
        done = true
        NSApp.terminate(nil)
    }
    func virtualMachine(_ virtualMachine: VZVirtualMachine, didStopWithError error: Error) { fail(error) }
    func fail(_ e:Error) {
        done = true
        log(e.localizedDescription)
        if !testMode { NSAlert(error:e).runModal() }
        exit(1)
    }
}
MainActor.assumeIsolated {
let app = NSApplication.shared
let launcher = Launcher()
app.setActivationPolicy(.regular)
app.delegate = launcher
app.run()
}
