package tech.ttrl.pairladder;
import android.app.Activity;
import android.os.Bundle;
import android.graphics.Color;
import android.net.Uri;
import android.view.View;
import android.webkit.*;
import android.widget.*;

/** HTTPS client shell; no trading engine, native signing or automatic activation. */
public final class MainActivity extends Activity {
    private WebView web;
    private Uri origin;
    private TextView message;
    private boolean allowed(String value) {
        Uri u = Uri.parse(value);
        return origin != null && "https".equalsIgnoreCase(u.getScheme()) && u.getUserInfo() == null
            && origin.getHost().equalsIgnoreCase(u.getHost() == null ? "" : u.getHost())
            && (origin.getPort() == -1 ? 443 : origin.getPort()) == (u.getPort() == -1 ? 443 : u.getPort());
    }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout layout = new LinearLayout(this); layout.setOrientation(LinearLayout.VERTICAL);
        layout.setPadding(16,16,16,16); layout.setBackgroundColor(Color.rgb(13,18,24));
        message = new TextView(this); message.setTextColor(Color.WHITE);
        message.setText("TTRL Paper Research — HTTPS Client\nRequires an owner-activated HTTPS backend. Live trading is locked.");
        layout.addView(message);
        final EditText address = new EditText(this); address.setTextColor(Color.WHITE);
        address.setSingleLine(true); address.setHint("https://your-owner-backend.example");
        address.setHintTextColor(Color.LTGRAY); address.setInputType(17); layout.addView(address);
        Button connect = new Button(this); connect.setText("Connect to owner backend"); layout.addView(connect);
        web = new WebView(this); WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true); s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false); s.setAllowContentAccess(false);
        s.setJavaScriptCanOpenWindowsAutomatically(false); s.setSupportMultipleWindows(false);
        s.setSavePassword(false);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, String url) { return !allowed(url); }
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, String url) {
                if (allowed(url)) return null;
                return new WebResourceResponse("text/plain", "UTF-8", new java.io.ByteArrayInputStream(new byte[0]));
            }
            @Override public void onReceivedSslError(WebView view, android.webkit.SslErrorHandler handler, android.net.http.SslError error) {
                handler.cancel(); message.setText("TLS certificate rejected. Connection stopped.");
            }
            @Override public void onReceivedError(WebView view, int code, String description, String url) {
                message.setText("Connection failed. Check the owner backend and activation.");
            }
        });
        layout.addView(web, new LinearLayout.LayoutParams(-1,0,1)); setContentView(layout);
        connect.setOnClickListener(new View.OnClickListener() { public void onClick(View v) {
            Uri candidate = Uri.parse(address.getText().toString().trim());
            if (!"https".equalsIgnoreCase(candidate.getScheme()) || candidate.getHost() == null
                || candidate.getUserInfo() != null || candidate.getQuery() != null || candidate.getFragment() != null
                || !(candidate.getPath() == null || candidate.getPath().equals("") || candidate.getPath().equals("/"))) {
                message.setText("Enter an HTTPS origin only, without credentials, path or query."); return;
            }
            web.stopLoading(); web.clearCache(true); web.clearHistory();
            CookieManager.getInstance().removeAllCookie(); WebStorage.getInstance().deleteAllData();
            origin = candidate;
            message.setText("Paper research client — authentication and permissions enforced by the backend.");
            web.loadUrl(candidate.toString());
        }});
    }
    @Override protected void onDestroy() { if (web != null) { web.stopLoading(); web.destroy(); } super.onDestroy(); }
}
