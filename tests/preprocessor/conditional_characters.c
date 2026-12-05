#if 'a' == 97 && '\n' == 10 && '\x41' == 65 && '\101' == 65
selected
#endif

#if '\177' == 127 && '\200' == -128 && '\xff' == -1 && '\377' + 1 == 0
int target_char_is_signed;
#else
#error preprocessing character constants must match signed target char
#endif
