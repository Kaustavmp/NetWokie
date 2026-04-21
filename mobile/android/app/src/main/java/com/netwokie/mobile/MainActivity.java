package com.netwokie.mobile;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.os.Bundle;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.TextView;
import android.widget.Toast;

import com.google.zxing.BarcodeFormat;
import com.google.zxing.MultiFormatWriter;
import com.google.zxing.common.BitMatrix;

public class MainActivity extends Activity {
    private static final String PREFS = "netwokie_mobile";
    private static final String KEY_BACKEND_URL = "backend_url";
    private static final String DEFAULT_URL = "http://10.0.80.33:5000";

    private EditText backendInput;
    private Button openButton;
    private Button pairButton;
    private Button closePairButton;
    private TextView statusText;
    private TextView pairingUrlText;
    private WebView webView;
    private View pairPanel;
    private View webPanel;
    private ImageView qrImage;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        backendInput = findViewById(R.id.backendInput);
        openButton = findViewById(R.id.openButton);
        pairButton = findViewById(R.id.pairButton);
        closePairButton = findViewById(R.id.closePairButton);
        statusText = findViewById(R.id.statusText);
        pairingUrlText = findViewById(R.id.pairingUrlText);
        webView = findViewById(R.id.webView);
        pairPanel = findViewById(R.id.pairPanel);
        webPanel = findViewById(R.id.webPanel);
        qrImage = findViewById(R.id.qrImage);

        configureWebView();

        SharedPreferences prefs = getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        String savedUrl = prefs.getString(KEY_BACKEND_URL, DEFAULT_URL);
        backendInput.setText(savedUrl);

        pairButton.setOnClickListener(v -> showPairPanel());
        closePairButton.setOnClickListener(v -> hidePairPanel());
        openButton.setOnClickListener(v -> openDashboard());

        backendInput.setOnEditorActionListener((textView, actionId, event) -> {
            if (actionId == EditorInfo.IME_ACTION_DONE) {
                openDashboard();
                return true;
            }
            return false;
        });

        backendInput.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {
            }

            @Override
            public void onTextChanged(CharSequence s, int start, int before, int count) {
                updatePairPreview(s.toString().trim());
            }

            @Override
            public void afterTextChanged(Editable s) {
            }
        });

        String initialUrl = prefs.getString(KEY_BACKEND_URL, DEFAULT_URL);
        if (normalizeUrl(initialUrl) == null) {
            initialUrl = DEFAULT_URL;
        }
        backendInput.setText(initialUrl);
        openUrl(initialUrl);
        hidePairPanel();
    }

    private void configureWebView() {
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);
        settings.setSupportZoom(true);
        settings.setBuiltInZoomControls(true);
        settings.setDisplayZoomControls(false);

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public void onPageFinished(WebView view, String url) {
                statusText.setText("Loaded: " + url);
            }
        });
    }

    private void showPairPanel() {
        pairPanel.setVisibility(View.VISIBLE);
        updatePairPreview(backendInput.getText().toString().trim());
    }

    private void hidePairPanel() {
        pairPanel.setVisibility(View.GONE);
    }

    private void openDashboard() {
        String rawUrl = backendInput.getText().toString().trim();
        if (rawUrl.isEmpty()) {
            Toast.makeText(this, "Enter the backend URL first.", Toast.LENGTH_SHORT).show();
            return;
        }

        String normalizedUrl = normalizeUrl(rawUrl);
        if (normalizedUrl == null) {
            Toast.makeText(this, "Use an http:// or https:// URL.", Toast.LENGTH_SHORT).show();
            return;
        }

        getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit()
            .putString(KEY_BACKEND_URL, normalizedUrl)
            .apply();

        openUrl(normalizedUrl);
        hidePairPanel();
    }

    private void openUrl(String url) {
        webPanel.setVisibility(View.VISIBLE);
        statusText.setText("Opening: " + url);
        webView.loadUrl(url);
    }

    private void updatePairPreview(String rawUrl) {
        String normalizedUrl = normalizeUrl(rawUrl);
        if (normalizedUrl == null) {
            pairingUrlText.setText("Enter a valid backend URL to generate a pairing QR.");
            qrImage.setImageDrawable(null);
            return;
        }

        pairingUrlText.setText(normalizedUrl);
        qrImage.setImageBitmap(createQrCode(normalizedUrl, 640));
    }

    private Bitmap createQrCode(String content, int size) {
        try {
            BitMatrix bitMatrix = new MultiFormatWriter().encode(content, BarcodeFormat.QR_CODE, size, size);
            Bitmap bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888);
            for (int x = 0; x < size; x++) {
                for (int y = 0; y < size; y++) {
                    bitmap.setPixel(x, y, bitMatrix.get(x, y) ? Color.BLACK : Color.WHITE);
                }
            }
            return bitmap;
        } catch (Exception exc) {
            statusText.setText("Could not render QR code.");
            return null;
        }
    }

    private String normalizeUrl(String rawUrl) {
        if (rawUrl == null) {
            return null;
        }

        String trimmed = rawUrl.trim();
        if (trimmed.startsWith("http://") || trimmed.startsWith("https://")) {
            return trimmed;
        }
        if (trimmed.contains(".")) {
            return "http://" + trimmed;
        }
        return null;
    }
}

