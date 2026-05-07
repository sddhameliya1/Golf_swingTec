from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.forms.widgets import PasswordInput, EmailInput
from api.models import Country, Profile, Category, Video, ImageLibrary, Lesson, LessonCategory, ExerciseLibrary, SevenStageSwingCategory, SevenStageSwingLibrary, VideoCourse, CategoryCourse
from django.utils.text import slugify
from django.http.request import QueryDict
from taggit.forms import TagWidget
from ckeditor.widgets import CKEditorWidget
from ckeditor_uploader.widgets import  CKEditorUploadingWidget
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _
class AuthForm(forms.Form):
    username = forms.CharField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Username", 
            'required':'True'
        }
    ))
    password = forms.CharField(widget=forms.PasswordInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Password", 
            'required':'True'
        }
    ))

class ChangePasswordForm(forms.Form):
    current_password = forms.CharField(widget=forms.PasswordInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Current Password", 
            'required':'True'
        }
    ))
    new_password = forms.CharField(widget=forms.PasswordInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"New Password", 
            'required':'True'
        }
    ))
    confirm_password = forms.CharField(widget=forms.PasswordInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Confirm Password", 
            'required':'True'
        }
    ))

class Admin_UpdateProfileForm(forms.Form):
    username = forms.CharField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Username", 
            'required':'True',
            'readonly':'readonly'
        }
    ))
    firstname = forms.CharField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"First name", 
            'required':'True'
        }
    ))
    lastname = forms.CharField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Last name", 
            'required':'True'
        }
    ))
    email = forms.EmailField(widget=forms.EmailInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Email", 
            'required':'True',
            'readonly':'readonly'
        }
    ))
gender = [
    (True, 'Male'),
    (False, 'Female'),
]

class Update_UserForm(forms.Form):
    username = forms.CharField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Username", 
            'required':'True',
            'readonly':'readonly'
        }
    ))
    firstname = forms.CharField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"First name", 
        }
    ))
    lastname = forms.CharField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Last name", 
        }
    ))
    email = forms.EmailField(widget=forms.EmailInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Email", 
            'required':'True',
            'readonly':'readonly'
        }
    ))
    country = forms.ModelChoiceField(
        queryset = Country.objects.all(),
        widget=forms.Select(
            attrs={
                'class':'form-control',
                'placeholder':"Country", 
            })
    )
    state = forms.CharField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"State", 
        }
    ))
    city = forms.CharField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"City", 
        }
    ))
    address = forms.CharField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Address", 
        }
    ))
    postcode = forms.IntegerField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Post code",
        }
    ))
    birthday = forms.CharField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"yyyy-mm-dd", 
        }
    ))
    gender = forms.ChoiceField(choices=gender,widget=forms.RadioSelect())
    phone = forms.CharField(widget=forms.TextInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Phone", 
        }
    ))
    # payment_log_practice = forms.BooleanField(required=False, label="Check this", disabled=True)
    # payment_log_lesson = forms.BooleanField(required=False, label="Check this", disabled=True)

    is_active = forms.BooleanField(required=False, label="Check this")
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = False
        self.fields['username'].required = False
        self.fields['firstname'].required = False
        self.fields['lastname'].required = False
        self.fields['country'].required = False
        self.fields['country'].empty_label = None
        self.fields['state'].required = False
        self.fields['city'].required = False
        self.fields['address'].required = False
        self.fields['postcode'].required = False
        self.fields['birthday'].required = False
        self.fields['phone'].required = False
    
    def clean(self):
        data = self.cleaned_data
        email = data['email']
        username = data['username']
        firstname = data['firstname']
        lastname = data['lastname']
        
        if len(email) == 0:
            self.add_error('email', "This field is required!")
            
        if len(username) == 0:
            self.add_error('username', "This field is required!")
        
        if len(firstname) == 0:
            self.add_error('firstname', "This field is required!")
        
        if len(lastname) == 0:
            self.add_error('lastname', "This field is required!")
 
        return data

class Upgrade_Form(forms.Form):
    is_coach = forms.BooleanField(required=False, label="Check this")

class Membership(forms.Form):
    title = forms.CharField(widget=forms.Textarea(  
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Title", 
            'required':'True',
            'style': 'height: 70px'
        }
    ))
    subtitle = forms.CharField(widget=forms.Textarea(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Subtitle", 
            'required':'True',
            'style': 'height: 70px'
        }
    ))
    price = forms.DecimalField(widget=forms.NumberInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Price", 
            'required':'True', 
            'id':'price_prac',
        }
    ))
    price_off = forms.DecimalField(widget=forms.NumberInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Price off", 
            'required':'True',
            'id':'price_off_prac',
        }
    ))
    number_of_days = forms.IntegerField(widget=forms.NumberInput(
        attrs = {
            'class' : 'form-control', 
            'placeholder':"Number of days", 
            'required':'True',
            'min' : 1,
        }
    ))

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ('name', 'description', 'slug', 'path_icon', 'tags')
        widgets = {
            'name': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'required':'True',
                    'placeholder':"Name", 
                    'id' : 'name_slug'
                }
            ),
            'description': forms.Textarea(
                attrs={
                    'class' : 'form-control', 
                    'required':'True',
                    'placeholder':"Description", 
                }
            ),
            'slug': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'required':'True',
                    'placeholder':"Slug", 
                    'id' : 'slug'
                }
            ),
            'path_icon' : forms.FileInput(
                attrs={
                    'required':'True',
                }
            ),
            'tags': forms.TextInput(
                attrs={
                    'class' : 'form-control d-none', 
                    'required':'True',
                    'placeholder':"Tag",
                    'data-role' : "tagsinput" ,
                    'is' : 'tags',
                }
            ),
        }

class UpdateCategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ('name', 'description', 'slug', 'path_icon', 'tags')
        widgets = {
            'name': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'required':'True',
                    'placeholder':"Name", 
                    'id' : 'name_slug'
                }
            ),
            'description': forms.Textarea(
                attrs={
                    'class' : 'form-control', 
                    'required':'True',
                    'placeholder':"Description", 
                }
            ),
            'slug': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'required':'True',
                    'placeholder':"Slug", 
                    'id' : 'slug'
                }
            ),
            'path_icon' : forms.FileInput(),
            'tags': forms.TextInput(
                attrs={
                    'class' : 'form-control d-none', 
                    'required':'True',
                    'placeholder':"Tag",
                    'data-role' : "tagsinput" ,
                    'is' : 'tags',
                }
            ),
        }

class VideoForm(forms.ModelForm):
    class Meta:
        model = Video
        fields = ('title', 'description', 'slug', 'tags', 'is_display', 'published_at', 'path_video', 'path_thumb')
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'required':'True',
                    'placeholder':"Title", 
                    'id' : 'name_slug'
                }
            ),
            'description' : forms.CharField(required=False,widget=CKEditorUploadingWidget()),
            # 'description' : CKEditorWidget(),
            'slug': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'required':'True',
                    'placeholder':"Slug", 
                    'id' : 'slug'
                }
            ),
            # 'tags': forms.TextInput(
            #     attrs={
            #         'class' : 'form-control', 
            #         'required':'True',
            #         'placeholder':"Tag",
            #         'is' : 'tags',
            #     }
            # ),
            'tags': forms.TextInput(
                attrs={
                    'class' : 'form-control d-none', 
                    'required':'True',
                    'placeholder':"Tag",
                    'data-role' : "tagsinput" ,
                    'is' : 'tags',
                }
            ),
            'is_display' : forms.CheckboxInput(
                attrs={
                    'id' : 'is_display'
                }
            ),
            'published_at' : forms.DateTimeInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"yyyy-mm-dd",
                    'id' : 'published_at'
                }
            ),
            'path_video' : forms.FileInput(
                attrs={
                    'required':'True',
                }
            ),
            'path_thumb' : forms.FileInput(
                attrs={
                    'required':'True',
                }
            ),
        } 

class UpdateVideoForm(forms.ModelForm):

    class Meta:
        model = Video
        fields = ('title', 'description', 'slug', 'tags', 'is_display', 'published_at', 'path_video', 'path_thumb')
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'required':'True',
                    'placeholder':"Title", 
                    'id' : 'name_slug'
                }
            ),
            'description' : forms.CharField(required=False,widget=CKEditorUploadingWidget()),
            # 'description' : CKEditorWidget(),
            'slug': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'required':'True',
                    'placeholder':"Slug", 
                    'id' : 'slug',
                    'display' : 'none'
                }
            ),
            # 'tags': forms.TextInput(
            #     attrs={
            #         'class' : 'form-control', 
            #         'required':'True',
            #         'placeholder':"Tag",
            #     }
            # ),
            'tags': forms.TextInput(
                attrs={
                    'class' : 'form-control d-none', 
                    'required':'True',
                    'placeholder':"Tag",
                    'data-role' : "tagsinput"    
                }
            ),
            'is_display' : forms.CheckboxInput(
                attrs={
                    'id' : 'is_display'
                }
            ),
            'published_at' : forms.DateTimeInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"yyyy-mm-dd",
                    'id' : 'published_at'
                }
            ),
            'path_video' : forms.FileInput(),
            'path_thumb' : forms.FileInput(),
        } 

class ImageLibraryForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ImageLibraryForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = False
        self.fields['image'].required = False

    class Meta:
        model = ImageLibrary
        fields = ( 'title', 'image')
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Title", 
                }
            ),
            'image' : forms.FileInput(),
        } 

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image is None:
            raise forms.ValidationError("Image can't empty!")
        return image

class ImageLibraryUpdateForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ImageLibraryUpdateForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = False
        self.fields['image'].required = False

    class Meta:
        model = ImageLibrary
        fields = ('image', 'title')
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Title",
                }),
            'image': forms.FileInput(
                attrs={
                    'required': False
                }),    
        }

class LessonForm(forms.ModelForm):
    
    def __init__(self, *args, **kwargs):
        super(LessonForm, self).__init__(*args, **kwargs)
        self.fields['lesson_category_id'].required = False
        self.fields['title'].required = False
        self.fields['subtitle'].required = False
        self.fields['published_at'].required = False
        self.fields['body'].required = False
        self.fields['slug'].required = False
        self.fields['tags'].required = False
        self.fields['published_at'].required = False

    class Meta:
        model = Lesson
        fields = ('lesson_category_id', 'title', 'subtitle', 'body', 'slug', 'tags', 'is_display', 'published_at')
        lesson_category_id = forms.ModelChoiceField(
            queryset = LessonCategory.objects.all()
        )
        widgets = {
            'lesson_category_id' : forms.Select(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Lesson category", 
                }
            ),
            'title': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Title", 
                    'id' : 'name_slug'
                }
            ),
            'subtitle': forms.Textarea(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Subtitle", 
                    'style': 'height: 100px'
                }
            ),
            'body' : forms.CharField(required=False,widget=CKEditorUploadingWidget()),
            'slug': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Slug", 
                    'id' : 'slug'
                }
            ),
            # 'tags': TagWidget(
            #     attrs={
            #         'class' : 'form-control', 
            #         'placeholder':"Tag",
            #         'id' : 'tags',
            #     }
            # ),
            'tags': TagWidget(
                attrs={
                    'class' : 'form-control d-none', 
                    'placeholder':"Tag",
                    'data-role' : "tagsinput" ,
                    'id' : 'tags',
                }
            ),
            'is_display' : forms.CheckboxInput(
                attrs={
                    'id' : 'is_display'
                }
            ),
            'published_at' : forms.DateTimeInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"yyyy-mm-dd",
                    'id' : 'published_at'
                }
            ),
        } 


    # def clean_title(self):
    #     title = self.cleaned_data['title']
    #     if len(title)  == 0:
    #         raise forms.ValidationError("Headline must be more than 5 characters.")
    #     return title

    def clean_title(self):
        e = self.cleaned_data.get('title')
        if len(e)  == 0:
            raise forms.ValidationError("Title can't empty!")
        return e
    
    def clean_subtitle(self):
        cleaned_data = self.cleaned_data
        e = cleaned_data.get('subtitle')
        if len(e)  == 0:
            raise forms.ValidationError("Subtitle can't empty!")
        return e

class SearchFormCkeditor(forms.Form):
    q = forms.CharField(label=_("Search files"), required=False)

class ExerciseLibraryForm(forms.ModelForm):
    
    def __init__(self, *args, **kwargs):
        super(ExerciseLibraryForm, self).__init__(*args, **kwargs)
        self.fields['lesson_category'].required = False
        self.fields['title'].required = False
        self.fields['subtitle'].required = False
        self.fields['body'].required = False
        self.fields['slug'].required = False

    class Meta:
        model = ExerciseLibrary
        fields = ('lesson_category', 'title', 'subtitle', 'body', 'slug', 'is_display')
        lesson_category = forms.ModelChoiceField(
            queryset = LessonCategory.objects.all()
        )
        widgets = {
            'lesson_category' : forms.Select(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Lesson category", 
                }
            ),
            'title': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Title", 
                    'id' : 'name_slug'
                }
            ),
            'subtitle': forms.Textarea(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Subtitle", 
                    'style': 'height: 100px'
                }
            ),
            'body' : forms.CharField(required=False,widget=CKEditorUploadingWidget()),
            'slug': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Slug", 
                    'id' : 'slug'
                }
            ),
            'is_display' : forms.CheckboxInput(
                attrs={
                    'id' : 'is_display'
                }
            ),
        } 


    # def clean_title(self):
    #     title = self.cleaned_data['title']
    #     if len(title)  == 0:
    #         raise forms.ValidationError("Headline must be more than 5 characters.")
    #     return title

    def clean_title(self):
        e = self.cleaned_data.get('title')
        if len(e)  == 0:
            raise forms.ValidationError("Title can't empty!")
        return e
    
    def clean_subtitle(self):
        cleaned_data = self.cleaned_data
        e = cleaned_data.get('subtitle')
        if len(e)  == 0:
            raise forms.ValidationError("Subtitle can't empty!")
        return e

class SevenStageSwingLibraryForm(forms.ModelForm):
    
    def __init__(self, *args, **kwargs):
        super(SevenStageSwingLibraryForm, self).__init__(*args, **kwargs)
        self.fields['seven_stage_swing_category'].required = False
        self.fields['title'].required = False
        self.fields['subtitle'].required = False
        self.fields['body'].required = False
        self.fields['slug'].required = False

    class Meta:
        model = SevenStageSwingLibrary
        fields = ('seven_stage_swing_category', 'title', 'subtitle', 'body', 'slug', 'is_display')
        seven_stage_swing_category = forms.ModelChoiceField(
            queryset = SevenStageSwingCategory.objects.all()
        )
        widgets = {
            'seven_stage_swing_category' : forms.Select(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Lesson category", 
                }
            ),
            'title': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Title", 
                    'id' : 'name_slug'
                }
            ),
            'subtitle': forms.Textarea(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Subtitle", 
                    'style': 'height: 100px'
                }
            ),
            'body' : forms.CharField(required=False,widget=CKEditorUploadingWidget()),
            'slug': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Slug", 
                    'id' : 'slug'
                }
            ),
            'is_display' : forms.CheckboxInput(
                attrs={
                    'id' : 'is_display'
                }
            ),
        } 


    # def clean_title(self):
    #     title = self.cleaned_data['title']
    #     if len(title)  == 0:
    #         raise forms.ValidationError("Headline must be more than 5 characters.")
    #     return title

    def clean_title(self):
        e = self.cleaned_data.get('title')
        if len(e)  == 0:
            raise forms.ValidationError("Title can't empty!")
        return e
    
    def clean_subtitle(self):
        cleaned_data = self.cleaned_data
        e = cleaned_data.get('subtitle')
        if len(e)  == 0:
            raise forms.ValidationError("Subtitle can't empty!")
        return e

class VideoCourseForm(forms.ModelForm):
    class Meta:
        model = VideoCourse
        fields = ('title', 'description', 'slug', 'path_video', 'path_thumb', "category_course")
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Title", 
                    'id' : 'name_slug'
                }
            ),
            'description' : forms.CharField(widget=CKEditorUploadingWidget()),
            # 'description' : CKEditorWidget(),
            'slug': forms.TextInput(
                attrs={
                    'class' : 'form-control', 
                    'placeholder':"Slug", 
                    'id' : 'slug'
                }
            ),
            'path_video' : forms.FileInput(
                attrs={
                }
            ),
            'path_thumb' : forms.FileInput(
                attrs={
                }
            ),
            'category_course': forms.Select(attrs={'class': 'form-control'}),
        } 
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['title'].required = False
        # self.fields['description'].required = False
        self.fields['slug'].required = False
        self.fields['path_video'].required = False
        self.fields['path_thumb'].required = False
        self.fields['category_course'].required = False
    
    def clean(self):
        title = self.cleaned_data.get('title','')
        slug = self.cleaned_data.get('slug','')
        path_video = self.cleaned_data.get('path_video','')
        path_thumb = self.cleaned_data.get('path_thumb','')
        category_course = self.cleaned_data.get('category_course','')
        
        if title is None or len(title) == 0:
            self.add_error('title', 'This field is required!')
            
        if slug is None or len(slug) == 0:
            self.add_error('slug', 'This field is required!')
            
        if path_video is None or len(path_video) == 0:
            self.add_error('path_video', 'This field is required!')
            
        if path_thumb is None or len(path_thumb) == 0:
            self.add_error('path_thumb', 'This field is required!')
        
        if category_course is None or not category_course.pk:
            self.add_error('category_course', 'This field is required!')



