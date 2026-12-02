import SwiftUI
import WebKit

@main struct TTRLClientApp: App {
    var body: some Scene { WindowGroup { ContentView() } }
}
struct ContentView: View {
    @State private var address = ""
    @State private var endpoint: URL?
    @State private var error = "Requires an owner-activated HTTPS backend. Paper research only."
    var body: some View {
        VStack {
            Text("TTRL Paper Research").font(.headline)
            Text(error).font(.caption)
            TextField("https://your-owner-backend.example", text: $address)
                .textInputAutocapitalization(.never).autocorrectionDisabled()
                .keyboardType(.URL).textFieldStyle(.roundedBorder)
            Button("Connect to owner backend") {
                guard let u = URLComponents(string: address.trimmingCharacters(in: .whitespacesAndNewlines)),
                      u.scheme?.lowercased() == "https", let host = u.host, !host.isEmpty,
                      u.user == nil, u.password == nil, u.query == nil, u.fragment == nil,
                      u.path.isEmpty || u.path == "/", let url = u.url else {
                    error = "Enter an HTTPS origin only, without credentials, path or query."; return
                }
                endpoint = url; error = "Authentication and permissions are enforced by the backend."
            }
            if let url = endpoint { OwnerWebView(url: url).id(url) }
            Spacer(minLength: 0)
        }.padding()
    }
}
struct OwnerWebView: UIViewRepresentable {
    let url: URL
    final class Coordinator: NSObject, WKNavigationDelegate {
        let origin: URL
        init(_ origin: URL) { self.origin = origin }
        func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                     decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
            guard let u = navigationAction.request.url, u.scheme?.lowercased() == "https",
                  u.host?.lowercased() == origin.host?.lowercased(),
                  (u.port ?? 443) == (origin.port ?? 443), u.user == nil, u.password == nil,
                  navigationAction.targetFrame != nil else { decisionHandler(.cancel); return }
            decisionHandler(.allow)
        }
        // No TLS override, JavaScript/native bridge, wallet signer or client-certificate handler.
    }
    func makeCoordinator() -> Coordinator { Coordinator(url) }
    func makeUIView(context: Context) -> WKWebView {
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = .nonPersistent()
        configuration.preferences.javaScriptCanOpenWindowsAutomatically = false
        configuration.allowsInlineMediaPlayback = false
        let web = WKWebView(frame: .zero, configuration: configuration)
        web.navigationDelegate = context.coordinator
        web.load(URLRequest(url: url)); return web
    }
    func updateUIView(_ view: WKWebView, context: Context) {}
    static func dismantleUIView(_ view: WKWebView, coordinator: Coordinator) {
        view.stopLoading(); view.navigationDelegate = nil
    }
}
