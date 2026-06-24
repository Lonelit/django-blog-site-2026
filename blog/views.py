from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Q, Count

from blog.forms import PostForm
from blog.models import Post, Category, Tag


def post_create(request):
    if request.method =="POST":
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            form.save_m2m()
            messages.success(request, 'пост создан!')
            return redirect(post.get_absolute_url())
    else:
        form = PostForm()
    return render(request,
                 'blog/post_form.html',
                  context={'form': form, 'title': 'Новый пост'})

def post_detail(request, pk):
    post = get_object_or_404(
        Post.objects.select_related('author', 'category').prefetch_related('tags','likes'),
        pk=pk,
    )
    return render(request, 'blog/post_detail.html', context={'post': post})

def post_list(request):
    """
    Главная страниуа со списком постов
    -поиск по заголовку итексту
    -фильтрация по автору, категории и тегу
    сортировка по дате, зоголовку и кол-ву лайков

    """
    # получаем все посты из БД
    # select_related (поля ForeignKey)
    # prefetch_related (поля ManytoMany)
    posts = Post.objects.select_related('author', 'category').prefetch_related('tags', 'likes')


    # получение из форм HTML запроса в GET-запросе
    query = request.GET.get('q', '').strip()
    author_id = request.GET.get('author','')
    category_id = request.GET.get('category','')
    tag_id = request.GET.get('tag','')
    sort = request.GET.get('sort','-created_at')

    if query:
        posts = posts.filter(Q(title__icontains=query) | Q(text__icontains=query))
        # __icontains регистронезависимое содержимое

    if author_id:
        posts = posts.filter(author_id=author_id)

    if category_id:
        posts = posts.filter(category_id=category_id)

    if tag_id:
        posts = posts.filter(tags__id=tag_id)

    # annotate добавляет каждому посту вычесленное поле likes.count
    # по нему можно сортировать список
    posts = posts.annotate(likes_count=Count('likes'))

    allowed_sort_fields = {
        '-created_at': '-created_at',
        'created_at': 'created_at',
        'title': 'title',
        '-title': '-title',
        '-likes': '-likes_count',
        'likes': 'likes_count',
    }
    posts = posts.order_by(allowed_sort_fields.get(sort), '-created_at')

    context = {
        'posts': posts,
        'query': query,
        'categories': Category.objects.all(),
        'authors': get_user_model().objects.all().order_by('username'),
        'tags': Tag.objects.all(),
        'selected_author':author_id,
        'selected_category':category_id,
        'selected_tag':tag_id,
        'selected_sort':sort
    }
    return render(request, template_name='blog/post_list.html', context=context)