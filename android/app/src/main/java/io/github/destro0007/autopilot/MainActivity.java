package io.github.destro0007.autopilot;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowInsets;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.Collections;

/**
 * The setup app itself. Its screens are packed inside this file, and only the bot that it installs is fetched fresh.
 * Google refuses sign-ins inside an app, so that one page opens in the phone's browser and comes back through ytautopilot://back.
 */
public class MainActivity extends Activity {
    static final String HOME = "https://destro0007.github.io/youtube-autopilot-app/";
    private static final int PICK = 1;
    private WebView web;
    private ValueCallback<Uri[]> picking;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        web = new WebView(this);
        web.setBackgroundColor(getColor(R.color.background));
        setContentView(web);
        if (Build.VERSION.SDK_INT >= 30) // keep clear of the status bar, the buttons and the keyboard
            web.setOnApplyWindowInsetsListener((v, in) -> {
                android.graphics.Insets i = in.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                ((android.view.View) v.getParent()).setPadding(i.left, i.top, i.right, i.bottom);
                return WindowInsets.CONSUMED;
            });
        if ((getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0) WebView.setWebContentsDebuggingEnabled(true); // test builds only
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        web.addJavascriptInterface(new Phone(), "AutopilotApp"); // only our own pages are ever shown in this view
        web.setWebViewClient(new Pages());
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> done, FileChooserParams p) {
                if (picking != null) picking.onReceiveValue(null);
                picking = done;
                try {
                    startActivityForResult(new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), PICK);
                } catch (ActivityNotFoundException e) {
                    picking = null;
                    return false;
                }
                return true;
            }
        });
        if (!finishSignIn(getIntent())) web.loadUrl(HOME);
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        finishSignIn(i);
    }

    /** Back from Google. The page checks that the state is the one it sent before it uses the code. */
    private boolean finishSignIn(Intent i) {
        Uri u = i.getData();
        if (u == null || !"ytautopilot".equals(u.getScheme())) return false;
        i.setData(null);
        web.loadUrl(HOME + "?" + (u.getEncodedQuery() == null ? "" : u.getEncodedQuery()));
        return true;
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        if (request != PICK || picking == null) return;
        picking.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(result, data));
        picking = null;
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        web.evaluateJavascript("(()=>{const b=document.getElementById('back');if(b&&b.offsetParent){b.click();return 1}return 0})()", r -> {
            if (!"1".equals(r)) moveTaskToBack(true);
        });
    }

    private void open(Uri u) {
        Intent i = new Intent(Intent.ACTION_VIEW, u).addCategory(Intent.CATEGORY_BROWSABLE);
        if ("https".equals(u.getScheme()) && "accounts.google.com".equals(u.getHost())) { // a browser tab on top of this app
            Bundle b = new Bundle();
            b.putBinder("android.support.customtabs.extra.SESSION", null);
            i.putExtras(b);
        }
        try {
            startActivity(i);
        } catch (ActivityNotFoundException | SecurityException e) {
            Toast.makeText(this, "ntfy".equals(u.getScheme()) ? "Install the ntfy app first." : "No app on this phone can open that.", Toast.LENGTH_LONG).show();
        }
    }

    private class Pages extends WebViewClient {
        private boolean ours(Uri u) {
            return u.toString().startsWith(HOME) && !u.getPath().endsWith("install.html");
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            if (ours(r.getUrl())) return false;
            open(r.getUrl());
            return true;
        }

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
            Uri u = r.getUrl();
            if (!ours(u) || !"GET".equals(r.getMethod())) return null;
            String name = u.getPath().substring(Uri.parse(HOME).getPath().length());
            if (name.isEmpty()) name = "index.html";
            if (name.endsWith(".json")) { // the newest bot, or the one that came with the app when there's no connection
                try {
                    HttpURLConnection c = (HttpURLConnection) new URL(HOME + name).openConnection();
                    c.setConnectTimeout(8000);
                    c.setReadTimeout(15000);
                    c.setUseCaches(false);
                    if (c.getResponseCode() == 200) return answer(name, c.getInputStream());
                } catch (IOException e) { /* use the packed one */ }
            }
            try {
                return answer(name, getAssets().open("app/" + name));
            } catch (IOException e) {
                return new WebResourceResponse("text/plain", "utf-8", 404, "Not found", Collections.emptyMap(), new ByteArrayInputStream(new byte[0]));
            }
        }

        private WebResourceResponse answer(String name, InputStream in) {
            String type = name.endsWith(".html") ? "text/html" : name.endsWith(".js") ? "text/javascript" : name.endsWith(".png") ? "image/png" : "application/json";
            return new WebResourceResponse(type, name.endsWith(".png") ? null : "utf-8", 200, "OK", Collections.singletonMap("Cache-Control", "no-store"), in);
        }
    }

    /** What a page inside an app can't do by itself. */
    private class Phone {
        private String read = "";

        @JavascriptInterface
        public String paste() {
            java.util.concurrent.CountDownLatch done = new java.util.concurrent.CountDownLatch(1);
            read = "";
            runOnUiThread(() -> {
                ClipData c = ((ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE)).getPrimaryClip();
                if (c != null && c.getItemCount() > 0) read = String.valueOf(c.getItemAt(0).coerceToText(MainActivity.this));
                done.countDown();
            });
            try {
                done.await(2, java.util.concurrent.TimeUnit.SECONDS);
            } catch (InterruptedException e) { /* nothing read */ }
            return read;
        }

        @JavascriptInterface
        public void copy(String text) {
            runOnUiThread(() -> ((ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("YouTube Autopilot", text)));
        }

        @JavascriptInterface
        public void share(String text) {
            runOnUiThread(() -> startActivity(Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text), null)));
        }
    }
}
