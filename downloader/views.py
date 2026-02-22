import yt_dlp
import os
import uuid
import requests
from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from .models import Download
import json
FFMPEG_PATH = r'C:\ffmpeg\ffmpeg-8.0.1-essentials_build\bin'
COOKIES_FILE = r'C:\insta-downloder\insta-downloader\instagram.txt'

def home(request):
    return render(request, 'home.html')

def get_media_type(url):
    if '/stories/' in url:
        return 'story'
    elif '/reel/' in url or '/reels/' in url:
        return 'reel'
    elif '/p/' in url:
        return 'post'
    else:
        return 'unknown'

@csrf_exempt
def preview_media(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            url = data.get('url', '').strip()

            if not url:
                return JsonResponse({'error': 'Please enter a URL'}, status=400)

            media_type = get_media_type(url)

            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'skip_download': True,
                'cookiefile': COOKIES_FILE,
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

            entries = info.get('entries') or []
            preview_items = []

            if entries:
                for i, entry in enumerate(entries):
                    preview_items.append({
                        'index': i + 1,
                        'thumbnail': entry.get('thumbnail', ''),
                        'type': 'video' if entry.get('vcodec') not in ['none', None, ''] else 'image',
                        'duration': entry.get('duration', 0),
                    })
            else:
                preview_items.append({
                    'index': 1,
                    'thumbnail': info.get('thumbnail', ''),
                    'type': 'video' if info.get('vcodec') not in ['none', None, ''] else 'image',
                    'duration': info.get('duration', 0),
                })

            return JsonResponse({
                'success': True,
                'title': info.get('title', ''),
                'thumbnail': info.get('thumbnail', ''),
                'media_type': media_type,
                'count': len(preview_items),
                'items': preview_items,
                'url': url,
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    return JsonResponse({'error': 'Invalid request'}, status=400)
@csrf_exempt
def download_media(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            url = data.get('url', '').strip()

            if not url:
                return JsonResponse({'error': 'Please enter a URL'}, status=400)

            media_type = get_media_type(url)
            unique_id = str(uuid.uuid4())[:8]
            output_template = os.path.join(settings.MEDIA_ROOT, f'media_{unique_id}_%(autonumber)s.%(ext)s')

            ydl_opts = {
                'format': 'bestvideo+bestaudio/best',
                'outtmpl': output_template,
                'merge_output_format': 'mp4',
                'quiet': True,
                'no_warnings': True,
                'ffmpeg_location': FFMPEG_PATH,
                'writethumbnail': False,
                'cookiefile': COOKIES_FILE,
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)

            results = []
            thumbnail = ''
            entries = info.get('entries') or []

            if entries:
                thumbnail = entries[0].get('thumbnail', '') if entries else ''
                for i, entry in enumerate(entries):
                    found_file = None
                    for f in sorted(os.listdir(settings.MEDIA_ROOT)):
                        if f.startswith(f'media_{unique_id}'):
                            if f'_{i+1:05d}.' in f or f'_{i+1:03d}.' in f:
                                found_file = f
                                break
                    if not found_file:
                        # fallback: grab any file with this unique_id not yet used
                        used = [r['url'].split('/')[-1] for r in results]
                        for f in sorted(os.listdir(settings.MEDIA_ROOT)):
                            if f.startswith(f'media_{unique_id}') and f not in used:
                                found_file = f
                                break

                    if found_file:
                        ext = found_file.split('.')[-1].lower()
                        is_video = ext in ['mp4', 'mkv', 'webm', 'mov']
                        results.append({
                            'url': f'/media/{found_file}',
                            'type': 'video' if is_video else 'image',
                            'quality': f'Item {i+1}',
                            'ext': ext,
                        })
            else:
                thumbnail = info.get('thumbnail', '')
                fname = None
                for f in os.listdir(settings.MEDIA_ROOT):
                    if f.startswith(f'media_{unique_id}'):
                        fname = f
                        break
                if fname:
                    ext = fname.split('.')[-1].lower()
                    is_video = ext in ['mp4', 'mkv', 'webm', 'mov']
                    results.append({
                        'url': f'/media/{fname}',
                        'type': 'video' if is_video else 'image',
                        'quality': 'HD with Audio' if is_video else 'Full Quality',
                        'ext': ext,
                    })

            ip = request.META.get('REMOTE_ADDR')
            Download.objects.create(
                url=url,
                media_type=media_type,
                title=info.get('title', ''),
                ip_address=ip
            )

            return JsonResponse({
                'success': True,
                'title': info.get('title', ''),
                'thumbnail': thumbnail,
                'media_type': media_type,
                'formats': results,
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    return JsonResponse({'error': 'Invalid request'}, status=400)

@csrf_exempt
def download_profile(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username', '').strip().replace('@', '').strip()

            if not username:
                return JsonResponse({'error': 'Please enter a username'}, status=400)

            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            }

            # Try Instagram's public page
            url = f'https://www.instagram.com/{username}/?__a=1&__d=dis'
            response = requests.get(url, headers=headers, timeout=10)

            # Try to find profile pic in response
            import re
            text = response.text
            match = re.search(r'"profile_pic_url_hd":"([^"]+)"', text)
            if not match:
                match = re.search(r'"profile_pic_url":"([^"]+)"', text)

            if match:
                pic_url = match.group(1).replace('\\u0026', '&')
                return JsonResponse({
                    'success': True,
                    'title': f'@{username} Profile Picture',
                    'thumbnail': pic_url,
                    'media_type': 'profile',
                    'formats': [{
                        'url': pic_url,
                        'type': 'image',
                        'quality': 'Full Size',
                        'ext': 'jpg',
                    }]
                })
            else:
                return JsonResponse({'error': 'Could not fetch profile picture. Instagram may be blocking the request. Try a different username.'}, status=400)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    return JsonResponse({'error': 'Invalid request'}, status=400)

@csrf_exempt
def proxy_thumbnail(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            url = data.get('url', '')
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            }
            response = requests.get(url, headers=headers, timeout=10)
            return HttpResponse(response.content, content_type=response.headers.get('Content-Type', 'image/jpeg'))
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    return JsonResponse({'error': 'Invalid request'}, status=400)

def privacy(request):
    return render(request, 'privacy.html')

def terms(request):
    return render(request, 'terms.html')

def dmca(request):
    return render(request, 'dmca.html')

def about(request):
    return render(request, 'about.html')
