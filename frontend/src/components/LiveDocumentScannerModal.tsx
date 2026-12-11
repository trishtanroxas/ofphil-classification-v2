'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Camera,
  CheckCircle2,
  FlipHorizontal,
  Loader2,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  X,
  AlertTriangle,
} from 'lucide-react';
import { fetchApi } from '@/lib/api';

const DOCUMENT_CATEGORIES = [
  'Government ID',
  'Certificate of Indigency',
  'Medical Certificate',
  'Electricity Bill',
  'Water Bill',
];

interface LiveQualityState {
  blurScore: number;
  brightness: number;
  glareRatio: number;
  motionScore: number;
  edgeDensity: number;
  isReady: boolean;
  guidance: string;
}

interface CapturedSide {
  originalBlob: Blob;
  originalUrl: string;
  derivativePreviewUrl: string | null;
  captureMode: 'auto' | 'manual';
  perspectiveCorrected: boolean;
  qualitySummary: string;
}

interface LiveDocumentScannerModalProps {
  isOpen: boolean;
  onClose: () => void;
  onScanSubmitted: (documentIds: string[]) => void;
  defaultPatientId?: string;
  defaultPatientName?: string;
  defaultDocumentType?: string;
}

export default function LiveDocumentScannerModal({
  isOpen,
  onClose,
  onScanSubmitted,
  defaultPatientId = 'M26-11-00001',
  defaultPatientName = 'Juan Dela Cruz',
  defaultDocumentType = 'Government ID',
}: LiveDocumentScannerModalProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const analysisCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const prevFrameRef = useRef<Uint8ClampedArray | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const steadyFramesRef = useRef<number>(0);

  const [documentType, setDocumentType] = useState(defaultDocumentType);
  const [patientId, setPatientId] = useState(defaultPatientId);
  const [patientName, setPatientName] = useState(defaultPatientName);
  const [captureBothSides, setCaptureBothSides] = useState(defaultDocumentType === 'Government ID');
  const [activeSide, setActiveSide] = useState<'front' | 'back'>('front');
  const [autoCaptureEnabled, setAutoCaptureEnabled] = useState(true);

  const [facingMode, setFacingMode] = useState<'environment' | 'user'>('environment');
  const [cameras, setCameras] = useState<MediaDeviceInfo[]>([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState<string>('');
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [cameraActive, setCameraActive] = useState(false);

  const [frontCapture, setFrontCapture] = useState<CapturedSide | null>(null);
  const [backCapture, setBackCapture] = useState<CapturedSide | null>(null);
  const [isProcessingPreview, setIsProcessingPreview] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitProgress, setSubmitProgress] = useState<string>('');
  const [submitError, setSubmitError] = useState<string | null>(null);

  const [quality, setQuality] = useState<LiveQualityState>({
    blurScore: 0,
    brightness: 0,
    glareRatio: 0,
    motionScore: 0,
    edgeDensity: 0,
    isReady: false,
    guidance: 'Position the document within the frame.',
  });

  const stopCameraStream = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    prevFrameRef.current = null;
    steadyFramesRef.current = 0;
    setCameraActive(false);
  }, []);

  const startCameraStream = useCallback(async () => {
    stopCameraStream();
    setCameraError(null);

    if (typeof window === 'undefined') return;
    if (!window.isSecureContext) {
      setCameraError(
        'Camera access requires a secure context (HTTPS or localhost). On mobile devices, access OFPHIL over HTTPS or use Upload Document.'
      );
      return;
    }
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setCameraError('Browser Camera API (getUserMedia) is unavailable on this device. Use Upload Document instead.');
      return;
    }

    try {
      const videoConstraints: MediaTrackConstraints = selectedDeviceId
        ? { deviceId: { exact: selectedDeviceId }, width: { ideal: 1920 }, height: { ideal: 1080 } }
        : { facingMode: { ideal: facingMode }, width: { ideal: 1920 }, height: { ideal: 1080 } };

      const stream = await navigator.mediaDevices.getUserMedia({ video: videoConstraints, audio: false });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraActive(true);

      const devices = await navigator.mediaDevices.enumerateDevices();
      setCameras(devices.filter((d) => d.kind === 'videoinput'));
    } catch (err: any) {
      const name = err?.name || '';
      if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
        setCameraError('Camera permission denied. Allow camera access in your browser settings or use Upload Document.');
      } else if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
        setCameraError('No camera was detected on this device. Connect a webcam or use Upload Document.');
      } else {
        setCameraError(err?.message || 'Unable to access camera. You may use Upload Document as a fallback.');
      }
    }
  }, [facingMode, selectedDeviceId, stopCameraStream]);

  const currentCapture = activeSide === 'front' ? frontCapture : backCapture;

  useEffect(() => {
    if (!isOpen) {
      stopCameraStream();
      return;
    }
    if (!currentCapture) {
      startCameraStream();
    } else {
      stopCameraStream();
    }
    return () => {
      stopCameraStream();
    };
  }, [isOpen, currentCapture, startCameraStream, stopCameraStream]);

  const captureFrame = useCallback(
    async (mode: 'auto' | 'manual') => {
      const video = videoRef.current;
      if (!video || video.videoWidth === 0 || video.videoHeight === 0 || isProcessingPreview) return;

      const fullCanvas = document.createElement('canvas');
      fullCanvas.width = video.videoWidth;
      fullCanvas.height = video.videoHeight;
      const ctx = fullCanvas.getContext('2d');
      if (!ctx) return;
      ctx.drawImage(video, 0, 0, fullCanvas.width, fullCanvas.height);

      const blob: Blob | null = await new Promise((resolve) =>
        fullCanvas.toBlob((b) => resolve(b), 'image/jpeg', 0.95)
      );
      if (!blob) return;

      stopCameraStream();
      const originalUrl = URL.createObjectURL(blob);
      setIsProcessingPreview(true);
      setSubmitError(null);

      let derivativePreviewUrl: string | null = null;
      let perspectiveCorrected = false;
      let qualitySummary = quality.guidance;

      try {
        const fd = new FormData();
        fd.append('file', blob, `scan_${activeSide}_${Date.now()}.jpg`);
        const previewRes = await fetchApi('/documents/scan/process-preview', {
          method: 'POST',
          body: fd,
        });
        if (previewRes) {
          derivativePreviewUrl = previewRes.derivative_preview_data_url || null;
          perspectiveCorrected = Boolean(previewRes.provenance?.perspective_corrected);
          qualitySummary = previewRes.quality?.guidance || qualitySummary;
        }
      } catch {
        // Fallback to showing unmodified original capture if preview endpoint is unreachable
      } finally {
        setIsProcessingPreview(false);
      }

      const captured: CapturedSide = {
        originalBlob: blob,
        originalUrl,
        derivativePreviewUrl,
        captureMode: mode,
        perspectiveCorrected,
        qualitySummary,
      };
      if (activeSide === 'front') {
        setFrontCapture(captured);
      } else {
        setBackCapture(captured);
      }
    },
    [activeSide, isProcessingPreview, quality.guidance, stopCameraStream]
  );

  // Lightweight CPU-only live frame quality assessment (never runs ML on live frames)
  useEffect(() => {
    if (!isOpen || !cameraActive || currentCapture) return;

    const timer = window.setInterval(() => {
      const video = videoRef.current;
      const canvas = analysisCanvasRef.current;
      if (!video || !canvas || video.videoWidth === 0) return;

      const aw = 240;
      const ah = 180;
      canvas.width = aw;
      canvas.height = ah;
      const ctx = canvas.getContext('2d', { willReadFrequently: true });
      if (!ctx) return;

      ctx.drawImage(video, 0, 0, aw, ah);
      const data = ctx.getImageData(0, 0, aw, ah).data;
      const gray = new Uint8ClampedArray(aw * ah);

      let sumBright = 0;
      let glarePixels = 0;
      for (let i = 0, p = 0; i < data.length; i += 4, p++) {
        const g = (data[i] * 77 + data[i + 1] * 150 + data[i + 2] * 29) >> 8;
        gray[p] = g;
        sumBright += g;
        if (g >= 248) glarePixels++;
      }
      const brightness = sumBright / gray.length;
      const glareRatio = glarePixels / gray.length;

      // Motion score vs previous frame
      let motionScore = 0;
      if (prevFrameRef.current && prevFrameRef.current.length === gray.length) {
        let diffSum = 0;
        for (let i = 0; i < gray.length; i += 2) {
          diffSum += Math.abs(gray[i] - prevFrameRef.current[i]);
        }
        motionScore = diffSum / (gray.length / 2);
      }
      prevFrameRef.current = gray;

      // Laplacian variance (blur) + edge density inside document guide region
      let lapSum = 0;
      let lapSqSum = 0;
      let lapCount = 0;
      let strongEdges = 0;
      for (let y = 16; y < ah - 16; y += 2) {
        for (let x = 20; x < aw - 20; x += 2) {
          const idx = y * aw + x;
          const lap = Math.abs(
            4 * gray[idx] - gray[idx - 1] - gray[idx + 1] - gray[idx - aw] - gray[idx + aw]
          );
          lapSum += lap;
          lapSqSum += lap * lap;
          lapCount++;
          if (lap > 28) strongEdges++;
        }
      }
      const lapMean = lapSum / Math.max(lapCount, 1);
      const blurScore = lapSqSum / Math.max(lapCount, 1) - lapMean * lapMean;
      const edgeDensity = strongEdges / Math.max(lapCount, 1);

      let guidance = 'Document ready for capture.';
      let ready = true;
      if (brightness < 55) {
        guidance = 'Improve lighting.';
        ready = false;
      } else if (brightness > 225) {
        guidance = 'Reduce excessive brightness.';
        ready = false;
      } else if (glareRatio > 0.12) {
        guidance = 'Tilt slightly to reduce glare.';
        ready = false;
      } else if (motionScore > 12) {
        guidance = 'Hold the camera steady.';
        ready = false;
      } else if (blurScore < 65) {
        guidance = 'Hold the camera steady (image blurry).';
        ready = false;
      } else if (edgeDensity < 0.03) {
        guidance = 'Position the document within the frame.';
        ready = false;
      }

      setQuality({
        blurScore: Math.round(blurScore),
        brightness: Math.round(brightness),
        glareRatio: Number(glareRatio.toFixed(3)),
        motionScore: Number(motionScore.toFixed(1)),
        edgeDensity: Number(edgeDensity.toFixed(3)),
        isReady: ready,
        guidance,
      });

      if (ready && autoCaptureEnabled) {
        steadyFramesRef.current += 1;
        if (steadyFramesRef.current >= 3) {
          steadyFramesRef.current = 0;
          captureFrame('auto');
        }
      } else {
        steadyFramesRef.current = 0;
      }
    }, 380);

    return () => window.clearInterval(timer);
  }, [isOpen, cameraActive, currentCapture, autoCaptureEnabled, captureFrame]);

  const handleRetake = () => {
    if (activeSide === 'front') {
      if (frontCapture) URL.revokeObjectURL(frontCapture.originalUrl);
      setFrontCapture(null);
    } else {
      if (backCapture) URL.revokeObjectURL(backCapture.originalUrl);
      setBackCapture(null);
    }
    setSubmitError(null);
  };

  const handleClose = () => {
    stopCameraStream();
    if (frontCapture) URL.revokeObjectURL(frontCapture.originalUrl);
    if (backCapture) URL.revokeObjectURL(backCapture.originalUrl);
    setFrontCapture(null);
    setBackCapture(null);
    setActiveSide('front');
    setSubmitError(null);
    onClose();
  };

  const handleConfirmAndProcess = async () => {
    if (!frontCapture) return;
    setIsSubmitting(true);
    setSubmitError(null);
    const createdIds: string[] = [];

    try {
      setSubmitProgress('Encrypting & submitting unmodified original capture...');
      const fdFront = new FormData();
      fdFront.append('file', frontCapture.originalBlob, `scan_front_${Date.now()}.jpg`);
      fdFront.append('document_type', documentType);
      fdFront.append('patient_id', patientId.trim() || 'M26-11-00001');
      fdFront.append('patient_name', patientName.trim() || 'Juan Dela Cruz');
      fdFront.append('document_side', captureBothSides ? 'front' : 'single');
      fdFront.append('capture_mode', frontCapture.captureMode);

      const frontDoc = await fetchApi('/documents/scan/submit', { method: 'POST', body: fdFront });
      createdIds.push(frontDoc.id);

      setSubmitProgress('Running Pipeline 1 (Stages 1–5) on captured document...');
      await fetchApi(`/documents/${frontDoc.id}/process`, { method: 'POST' });

      if (captureBothSides && backCapture) {
        setSubmitProgress('Submitting back-side capture & running Pipeline 1...');
        const fdBack = new FormData();
        fdBack.append('file', backCapture.originalBlob, `scan_back_${Date.now()}.jpg`);
        fdBack.append('document_type', documentType);
        fdBack.append('patient_id', patientId.trim() || 'M26-11-00001');
        fdBack.append('patient_name', patientName.trim() || 'Juan Dela Cruz');
        fdBack.append('document_side', 'back');
        fdBack.append('capture_mode', backCapture.captureMode);
        fdBack.append('linked_front_document_id', frontDoc.id);

        const backDoc = await fetchApi('/documents/scan/submit', { method: 'POST', body: fdBack });
        createdIds.push(backDoc.id);
        await fetchApi(`/documents/${backDoc.id}/process`, { method: 'POST' });
      }

      onScanSubmitted(createdIds);
      handleClose();
    } catch (err: any) {
      setSubmitError(err?.message || 'Failed to submit scanned document.');
    } finally {
      setIsSubmitting(false);
      setSubmitProgress('');
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-3 sm:p-4">
      <div className="bg-white rounded-2xl border border-[#D5E2D9] shadow-2xl w-full max-w-3xl max-h-[94vh] overflow-y-auto">
        {/* Header */}
        <div className="px-5 py-3.5 border-b border-[#E2E8F0] flex items-center justify-between bg-[#F8FAF9]">
          <div className="flex items-center gap-2">
            <Camera size={18} className="text-[#0B6B3A]" />
            <div>
              <h2 className="text-sm font-bold text-[#0F172A]">Live Document Scanner</h2>
              <p className="text-[11px] text-[#64748B]">
                Local camera capture • Original preserved unmodified for Stage 4A/4C forensics
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleClose}
            className="p-1.5 rounded-lg text-[#64748B] hover:bg-[#E2E8F0] transition cursor-pointer"
            aria-label="Close scanner"
          >
            <X size={16} />
          </button>
        </div>

        <div className="p-4 sm:p-5 space-y-4">
          {/* Document Metadata Controls */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <div>
              <label className="block font-semibold text-[#334155] mb-1">Document Category</label>
              <select
                value={documentType}
                onChange={(e) => {
                  setDocumentType(e.target.value);
                  setCaptureBothSides(e.target.value === 'Government ID');
                }}
                className="w-full px-2.5 py-1.5 rounded-lg border border-[#CBD5E1] bg-white"
              >
                {DOCUMENT_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-semibold text-[#334155] mb-1">Patient ID</label>
              <input
                type="text"
                value={patientId}
                onChange={(e) => setPatientId(e.target.value)}
                className="w-full px-2.5 py-1.5 rounded-lg border border-[#CBD5E1]"
              />
            </div>
            <div>
              <label className="block font-semibold text-[#334155] mb-1">Patient Name</label>
              <input
                type="text"
                value={patientName}
                onChange={(e) => setPatientName(e.target.value)}
                className="w-full px-2.5 py-1.5 rounded-lg border border-[#CBD5E1]"
              />
            </div>
          </div>

          {/* Front / Back & Auto-Capture Bar */}
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs bg-[#F8FAFC] px-3 py-2 rounded-lg border border-[#E2E8F0]">
            <div className="flex items-center gap-3">
              <label className="flex items-center gap-1.5 cursor-pointer font-medium text-[#334155]">
                <input
                  type="checkbox"
                  checked={captureBothSides}
                  onChange={(e) => {
                    setCaptureBothSides(e.target.checked);
                    if (!e.target.checked) setActiveSide('front');
                  }}
                />
                Front &amp; Back Capture
              </label>
              {captureBothSides && (
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => setActiveSide('front')}
                    className={`px-2.5 py-1 rounded-md font-semibold cursor-pointer ${
                      activeSide === 'front' ? 'bg-[#0B6B3A] text-white' : 'bg-white border border-[#CBD5E1] text-[#334155]'
                    }`}
                  >
                    Front {frontCapture ? '✓' : ''}
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveSide('back')}
                    className={`px-2.5 py-1 rounded-md font-semibold cursor-pointer ${
                      activeSide === 'back' ? 'bg-[#0B6B3A] text-white' : 'bg-white border border-[#CBD5E1] text-[#334155]'
                    }`}
                  >
                    Back {backCapture ? '✓' : ''}
                  </button>
                </div>
              )}
            </div>

            <div className="flex items-center gap-2">
              <label className="flex items-center gap-1.5 cursor-pointer font-medium text-[#334155]">
                <input
                  type="checkbox"
                  checked={autoCaptureEnabled}
                  onChange={(e) => setAutoCaptureEnabled(e.target.checked)}
                />
                <Sparkles size={12} className="text-[#0B6B3A]" /> Auto-Capture
              </label>
              {cameras.length > 1 && !currentCapture && (
                <button
                  type="button"
                  onClick={() => {
                    setSelectedDeviceId('');
                    setFacingMode((m) => (m === 'environment' ? 'user' : 'environment'));
                  }}
                  className="px-2 py-1 bg-white border border-[#CBD5E1] rounded-md text-[#334155] flex items-center gap-1 cursor-pointer"
                  title="Switch Front/Rear Camera"
                >
                  <FlipHorizontal size={12} /> Flip
                </button>
              )}
            </div>
          </div>

          {/* Live Camera Viewport OR Captured Preview */}
          <div className="relative bg-black rounded-xl overflow-hidden aspect-[4/3] flex items-center justify-center">
            {cameraError ? (
              <div className="p-6 text-center text-white space-y-2 max-w-md">
                <AlertTriangle size={28} className="mx-auto text-amber-400" />
                <p className="text-xs font-medium">{cameraError}</p>
                <button
                  type="button"
                  onClick={startCameraStream}
                  className="px-3 py-1.5 bg-white/15 hover:bg-white/25 rounded-lg text-xs font-semibold cursor-pointer"
                >
                  Retry Camera
                </button>
              </div>
            ) : currentCapture ? (
              <img
                src={currentCapture.derivativePreviewUrl || currentCapture.originalUrl}
                alt="Scanned document preview"
                className="w-full h-full object-contain bg-[#0F172A]"
              />
            ) : (
              <>
                <video
                  ref={videoRef}
                  playsInline
                  muted
                  autoPlay
                  className="w-full h-full object-cover"
                />
                {/* Document Alignment Guide Overlay */}
                <div className="pointer-events-none absolute inset-6 sm:inset-8 border-2 border-dashed rounded-xl transition-colors duration-200 flex items-end justify-center pb-3"
                  style={{ borderColor: quality.isReady ? '#22C55E' : '#FACC15' }}
                >
                  <span
                    className={`px-3 py-1 rounded-full text-xs font-semibold shadow-md ${
                      quality.isReady ? 'bg-emerald-600/90 text-white' : 'bg-black/75 text-amber-300'
                    }`}
                  >
                    {quality.guidance}
                  </span>
                </div>
              </>
            )}
            <canvas ref={analysisCanvasRef} className="hidden" />
          </div>

          {/* Real-Time Quality Indicators */}
          {!currentCapture && cameraActive && (
            <div className="grid grid-cols-4 gap-2 text-[11px] text-center">
              <div className="bg-[#F8FAFC] p-2 rounded-lg border border-[#E2E8F0]">
                <div className="text-[#64748B]">Sharpness</div>
                <div className="font-bold text-[#0F172A]">{quality.blurScore}</div>
              </div>
              <div className="bg-[#F8FAFC] p-2 rounded-lg border border-[#E2E8F0]">
                <div className="text-[#64748B]">Lighting</div>
                <div className="font-bold text-[#0F172A]">{quality.brightness}</div>
              </div>
              <div className="bg-[#F8FAFC] p-2 rounded-lg border border-[#E2E8F0]">
                <div className="text-[#64748B]">Glare</div>
                <div className="font-bold text-[#0F172A]">{(quality.glareRatio * 100).toFixed(1)}%</div>
              </div>
              <div className="bg-[#F8FAFC] p-2 rounded-lg border border-[#E2E8F0]">
                <div className="text-[#64748B]">Stability</div>
                <div className="font-bold text-[#0F172A]">{quality.motionScore <= 12 ? 'Steady' : 'Moving'}</div>
              </div>
            </div>
          )}

          {currentCapture && (
            <div className="flex items-center justify-between text-xs bg-emerald-50 border border-emerald-200 text-emerald-900 px-3 py-2 rounded-lg">
              <div className="flex items-center gap-2">
                <ShieldCheck size={15} className="text-emerald-700" />
                <span>
                  Captured ({currentCapture.captureMode}) •{' '}
                  {currentCapture.perspectiveCorrected ? 'Perspective preview generated' : 'Original framing preserved'} •
                  Unmodified original retained for Stage 4A/4C
                </span>
              </div>
            </div>
          )}

          {submitError && (
            <div className="text-xs bg-red-50 border border-red-200 text-red-700 px-3 py-2 rounded-lg">
              {submitError}
            </div>
          )}

          {submitProgress && (
            <div className="flex items-center gap-2 text-xs bg-blue-50 border border-blue-200 text-blue-800 px-3 py-2 rounded-lg">
              <Loader2 size={14} className="animate-spin" />
              <span>{submitProgress}</span>
            </div>
          )}

          {/* Action Buttons */}
          <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[#E2E8F0]">
            <button
              type="button"
              onClick={handleClose}
              disabled={isSubmitting}
              className="px-3.5 py-2 text-xs font-semibold text-[#475569] bg-white hover:bg-[#F1F5F9] border border-[#CBD5E1] rounded-lg cursor-pointer"
            >
              Cancel
            </button>

            <div className="flex items-center gap-2">
              {!currentCapture ? (
                <button
                  type="button"
                  onClick={() => captureFrame('manual')}
                  disabled={!cameraActive || isProcessingPreview}
                  className="px-4 py-2 text-xs font-semibold text-white bg-[#0B6B3A] hover:bg-[#064826] disabled:opacity-50 rounded-lg flex items-center gap-1.5 cursor-pointer"
                >
                  {isProcessingPreview ? <Loader2 size={14} className="animate-spin" /> : <Camera size={14} />}
                  Capture {captureBothSides ? `(${activeSide === 'front' ? 'Front' : 'Back'})` : 'Document'}
                </button>
              ) : (
                <>
                  <button
                    type="button"
                    onClick={handleRetake}
                    disabled={isSubmitting}
                    className="px-3.5 py-2 text-xs font-semibold text-[#334155] bg-white hover:bg-[#F8FAFC] border border-[#CBD5E1] rounded-lg flex items-center gap-1.5 cursor-pointer"
                  >
                    <RefreshCw size={13} /> Retake
                  </button>
                  {captureBothSides && activeSide === 'front' && !backCapture && (
                    <button
                      type="button"
                      onClick={() => setActiveSide('back')}
                      className="px-4 py-2 text-xs font-semibold text-white bg-[#0F766E] hover:bg-[#115E59] rounded-lg flex items-center gap-1.5 cursor-pointer"
                    >
                      <Camera size={14} /> Capture Back Side
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={handleConfirmAndProcess}
                    disabled={isSubmitting || !frontCapture}
                    className="px-4 py-2 text-xs font-semibold text-white bg-[#0B6B3A] hover:bg-[#064826] disabled:opacity-50 rounded-lg flex items-center gap-1.5 cursor-pointer"
                  >
                    {isSubmitting ? <Loader2 size={14} className="animate-spin" /> : <CheckCircle2 size={14} />}
                    Confirm &amp; Process
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
