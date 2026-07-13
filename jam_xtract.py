# This script decodes a JAM video file (LZSS is used)
# differential LZSS decoding is still buggy, but LZSS decoding works perfectly
# Coded by @rommix0 (6/3/2023)
# Version 1.1 (7/2/2024)
#
# Added directory creation functions

from shutil import get_terminal_size
from subprocess import call
from struct import unpack, pack
from os.path import isdir
from os import makedirs
from sys import argv, exit
from io import BytesIO
from tqdm import tqdm
import cv2, numpy as np
def create_dir(name='frames'):
    if not isdir(name):
        makedirs(name)
def print_separator(s='_'):
    print(s * get_terminal_size().columns)
def createNewFrame(sx=320, sy=240):
    return np.zeros([sy, sx, 3], dtype='uint8')
def loadPalette(data, old_pal):
    if len(data) == 768:
        pal = np.fliplr(np.frombuffer(data, dtype='uint8').reshape((256,3)))
    else:
        new_colors = np.fliplr(np.frombuffer(data, dtype='uint8').reshape((len(data) // 3,3)))
        pal = np.copy(old_pal)
        pal[-len(new_colors):] = new_colors
    return pal
def decodeImage(frame, data, pal):
    ssy, ssx = frame.shape[:2]
    for x, i in enumerate(data):
        if x // ssx > ssy - 1: break
        frame[x // ssx, x % ssx] = pal[i]
def decode_lzs(data, data2, mode=1, verbose=False):
    # Mode 0: regular LZSS
    # Mode 1: differential LZSS (buggy)
    sz = 2081 if mode == 1 else 1024
    tmp = 0; old_loc = 0; swi = 0
    ff = BytesIO(data); buff = b''
    if mode == 1:
        slider = np.zeros(sz, dtype='uint8')
    else:
        ff2 = BytesIO(data2)
    while True:
        #0 - copy, 1 - literal
        data = ff.read(4)
        if len(data) < 4: break
        
        flag = unpack('<I', data)[0]
        if verbose: print('flag -> ' + str(np.binary_repr(flag, width=32)))
        for i in range(32):
            m = flag & 0x1
            if m == 0:
                data = ff.read(2)
                if len(data) < 2: break
                word = unpack('<H', data)[0]
                copy_len = np.uint8(((word & 0xF800) >> 11) + 3)
                copy_offset = np.int16(word & 0x7FF)
                if mode == 1:
                    copy_offset -= sz
                else:
                    copy_offset *= -1
                
                if verbose: print('lzs parameters: ' + str(copy_offset) + ' -> ' + str(copy_len))
                
                if mode == 1:
                    chunk = slider[copy_offset:]
                    data = chunk[:copy_len]
                    buff += data.tobytes()
                    
                    slider = np.roll(slider, -len(data))
                    slider[-len(data):] = data
                else:
                    if swi == 1:
                        if copy_offset < 0 and swi == 1:
                            old_loc = ff2.tell(); tmp = 1
                            ff2.seek(copy_offset, 1)
                    else:
                        if copy_offset == 0: swi == 1
                    data = ff2.read(copy_len)
                    if tmp == 1:
                        ff2.seek(old_loc); tmp = 0
                    buff += data
            elif m == 1:
                data = ff.read(1)
                buff += data
                if verbose: print('data read: ' + str(ord(data)))
                if mode == 1:
                    slider = np.roll(slider, -1)
                    slider[-1] = unpack('<B', data)[0]
                else:
                    _ = ff2.read(1)
            flag >>= 1
        if verbose: print('\n')
    return buff
def displayFrame(frame, wait=0):
    #i = cv2.resize(frame, (960, 720))
    cv2.imshow('frame', frame)
    cv2.waitKey(wait)
chk = {0: 'Frame', 2: 'Palette', 3: 'Adaptive Palette'}
cmp = {0: 'Differential LZSS', 1: 'LZSS', 2: 'Unpacked'}

file = argv[1]
stm = '.'.join(file.split('.')[:-1])

create_dir()
create_dir(f'frames/{stm}')

print_separator()
print('\nConverting \"' + file.upper() + '\"...')

# Uncomment this to create directory for frames
#call('mkdir frames', shell=True)
pal = np.zeros([256, 3], dtype='uint8')
prev_data = b''

with open(file, 'rb') as f:
    sig, sx, sy, num_of_frames = unpack('<4sIII', f.read(16))
    if sig != b'JAM\x00':
        print('Error: Not a JAM video file!')
        exit(1)
    print('\n+ Resolution: ' + str(sx) + 'x' + str(sy))
    print('+ Number of frames: ' + str(num_of_frames))
    frame = createNewFrame(sx, sy); c = 0; fff = 0
    
    while fff < num_of_frames:
        data = f.read(16)
        if len(data) < 16: break
        chunk_type, compress_mode, pk_sz, unpk_sz = unpack('<IIII', data)
        pk_sz -= 16
    
        print('\n+ Chunk #' + str(c) + '...')
        if chunk_type == 0:
            print('\t- Type: ' + chk.get(chunk_type) + ' (' + str(fff + 1) + '/' + str(num_of_frames) + ')')
            print('\t- Compression: ' + cmp.get(compress_mode))
            print('\t- Packed size: ' + str(pk_sz))
        else:
            print('\t- Type: ' + chk.get(chunk_type))
        print('\t- Unpacked size: ' + str(unpk_sz))
    
        data = f.read(pk_sz)
        
        if chunk_type == 0:
            if compress_mode == 1:
                data = decode_lzs(data, data)
            elif compress_mode == 0:
                data = decode_lzs(data, prev_data, mode=0)
            prev_data = data
            if len(data) != unpk_sz:
                print('Error: data didn\'t unpack correctly!')
                print('(should have been ' + str(unpk_sz) + ' but got ' + str(len(data)) + ')')
                exit(1)
            decodeImage(frame, data, pal)
            displayFrame(frame, wait=1)
            
            cv2.imwrite(f'frames/{stm}/' + str(fff).zfill(5) + '.png', frame)
            fff += 1
        elif chunk_type == 2:
            pal = loadPalette(data, pal)
        elif chunk_type == 3:
            print('\033[1;31mAdaptive palette data:')
            print(data)
            print('\033[0m\n')
        c += 1
print('...Done!')