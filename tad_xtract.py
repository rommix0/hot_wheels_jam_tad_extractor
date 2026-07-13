# TAD Xtract
#
# author: anthony c bartman
# date:   5/29/2023, 7/13/2026

from struct import unpack
from os import makedirs
import sys
file = sys.argv[1]
stem = file.split('.')[0]
makedirs(stem, exist_ok=True)

with open(file, 'rb') as f:
    special_note = f.read(0x7C).decode('latin-1').rstrip('\x00')
    print('\n' + special_note + '\n')

    num_of_pointers = unpack('<I', f.read(4))[0]
    sound_loc = unpack('<%dI' % num_of_pointers, f.read(num_of_pointers * 4))
    for c, i in enumerate(sound_loc, 1):
        f.seek(i)
        block_check = f.read(16)
        if block_check != b'TR\x01\x01\x01\x01\x01\x01\x01\x01\x01\x01\x01\x01\x01\x01':
            print('Error: sound block invalid!')
            sys.exit(1)
        real_filename = f.read(12).decode('latin-1')
        audio_len = unpack('<I', f.read(4))[0]
        
        print('+ Writing audio #' + str(c) + ' to \"' + real_filename + '\"')
        with open(f'{stem}/{real_filename}', 'wb') as g:
            g.write(f.read(audio_len))
